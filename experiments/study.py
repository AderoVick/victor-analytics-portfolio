"""Known-truth study: did the late-November discount pay, and can the sales ledger tell?

The report's generator (``src.simulate``) gives online lines in the last week of November
a 12.5% discount and 22% more units. This study reruns that generator many times, with
the promotion's true lift set to a range of values and under four conditions, and keeps
for every simulated year a paired counterfactual: the same random draws without the
promotion. The true effect of the promotion on net revenue is the difference between the
two. Five ways of answering "did the discount pay?" are scored against it:

* ``report``  the report's discount scenario: units held fixed, so going back to the
              routine discounts always adds back the extra discount (the page's method)
* ``ba``      before and after: online sales in the promotion week against the four weeks
              before it, with a weekend term
* ``did``     difference in differences: the same comparison for the ratio of online to
              retail sales
* ``did_year`` the online-to-retail ratio over the whole year, with terms for the
              promotion week and the two weeks after it
* ``holdout`` a different design: the promotion runs online in two regions only, and the
              ratio of their total sales (both channels) to the other two regions' is
              compared over the same weeks

    python experiments/study.py            # every condition (a few minutes)
    python experiments/study.py --quick --out somewhere   # a fast check with 60 years per cell

Writes results/study_years.csv.gz (one row per simulated year and design),
results/sensitivity_years.csv.gz, results/ledger.json and results/study_meta.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.etl.sales import CHANNELS, PRODUCTS, REGIONS, price_line  # noqa: E402
from src.simulate import (BASE_UNITS, GIFT, GIFT_MONTH, MONTHLY, NOISE, ONLINE, PRICES,  # noqa: E402
                          PROMO_DISCOUNT, PROMO_FIRST_DAY, PROMO_LIFT, PROMO_MONTH, ROUTINE_DISCOUNT,
                          ROUTINE_SHARE, SCALE, WEEKEND, simulate)

RESULTS = ROOT / "results"
DAYS = pd.date_range("2025-01-01", periods=365, freq="D")
NR, NC, NP = len(REGIONS), len(CHANNELS), len(PRODUCTS)
ONLINE_IX = CHANNELS.index("Online")
TREATED = ("Nairobi", "Kisumu")          # holdout design: the promotion runs here only
LIFTS = (0.0, 0.10, 0.22, 0.35)          # true lifts in the main grid (0.22 is the report's)
YEARS = 1000                             # simulated years per condition, lift and design
CURVE_LIFTS = tuple(np.round(np.arange(0, 0.401, 0.02), 2))
CURVE_YEARS = 300
CHUNK = 100
ESTIMATORS = ("report", "ba", "did", "did_year", "holdout")

PROMO = np.asarray((DAYS.month == PROMO_MONTH) & (DAYS.day >= PROMO_FIRST_DAY))
first = int(np.argmax(PROMO))
PRE = np.zeros(365, bool)
PRE[first - 28:first] = True             # four full weeks before, Monday to Sunday
POST = np.zeros(365, bool)
POST[first + 7:first + 21] = True        # the two weeks after
WEEKEND_DAY = np.asarray(DAYS.day_of_week >= 5)
PROMO_RATE = int(Decimal(PROMO_DISCOUNT) * 1000)        # per mille
ROUTINE_RATE = int(Decimal(ROUTINE_DISCOUNT) * 1000)
BREAK_EVEN = (1 - ROUTINE_SHARE * float(ROUTINE_DISCOUNT)) / (1 - float(PROMO_DISCOUNT)) - 1


@dataclass(frozen=True)
class Condition:
    key: str
    label: str
    shock_sd: float = 0.0     # innovation SD of a shared daily log-demand shock, AR(1)
    shock_phi: float = 0.0
    surge: float = 1.0        # demand multiplier in the promotion week, all lines
    switch: float = 0.0       # share of retail units lost to the online promotion
    dip: float = 0.0          # share of online units lost in the two weeks after


CONDITIONS = (
    Condition("base", "The report's generator"),
    Condition("busy", "Busy season: shared daily shocks and a 25% surge in the promotion week",
              shock_sd=0.08, shock_phi=0.6, surge=1.25),
    Condition("switch", "Channel switching: retail loses 10% of units in the promotion week", switch=0.10),
    Condition("dip", "Pull-forward: online sales 15% lower for two weeks after", dip=0.15),
)


def static_level() -> np.ndarray:
    """Expected units before noise for every day, region, channel and product."""
    base = np.array([BASE_UNITS[p] for p in PRODUCTS])
    scale = np.array([SCALE[r] for r in REGIONS])
    mix = np.array([[ONLINE[r] if c == "Online" else 1 - ONLINE[r] for c in CHANNELS] for r in REGIONS])
    monthly = np.array(MONTHLY)[DAYS.month - 1]
    weekly = np.where(WEEKEND_DAY[:, None], np.array([WEEKEND[c] for c in CHANNELS])[None, :], 1.0)
    gift = np.where((DAYS.month == GIFT_MONTH)[:, None] & (np.array(PRODUCTS) == "Mugs")[None, :], GIFT, 1.0)
    return (monthly[:, None, None, None] * scale[None, :, None, None] * mix[None, :, :, None]
            * base[None, None, None, :] * weekly[:, None, :, None] * gift[:, None, None, :])


LEVEL = static_level()                                         # (365, regions, channels, products)
PRICE = np.array([int(Decimal(PRICES[p]) * 100) for p in PRODUCTS])   # cents


def masks(design: str) -> dict:
    regions = np.array([r in TREATED for r in REGIONS]) if design == "holdout" else np.ones(NR, bool)
    online = np.arange(NC) == ONLINE_IX
    cell = regions[:, None, None] & online[None, :, None] & np.ones(NP, bool)[None, None, :]
    retail = regions[:, None, None] & ~online[None, :, None] & np.ones(NP, bool)[None, None, :]
    return {"regions": regions,
            "promo": PROMO[:, None, None, None] & cell[None],
            "switch": PROMO[:, None, None, None] & retail[None],
            "dip": POST[:, None, None, None] & cell[None]}


def priced(units: np.ndarray, rate: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Gross and net cents; the line discount rounds half up, as in src.etl.sales."""
    gross = units * PRICE
    discount = (gross * rate + 500) // 1000
    return gross, gross - discount


def simulate_years(n: int, lift: float, cond: Condition, design: str, rng: np.random.Generator,
                   draws: tuple | None = None) -> dict:
    """n paired years: with the promotion, and the same draws without it."""
    shape = (n, 365, NR, NC, NP)
    u_discount, u_noise = draws if draws is not None else (rng.random(shape), rng.random(shape))
    expected = LEVEL[None] * (NOISE[0] + (NOISE[1] - NOISE[0]) * u_noise)
    if cond.shock_sd:
        z = np.zeros((n, 365))
        e = rng.normal(0, cond.shock_sd, (n, 365))
        z[:, 0] = e[:, 0] / np.sqrt(1 - cond.shock_phi ** 2)
        for t in range(1, 365):
            z[:, t] = cond.shock_phi * z[:, t - 1] + e[:, t]
        expected = expected * np.exp(z)[:, :, None, None, None]
    if cond.surge != 1:
        expected[:, PROMO] *= cond.surge
    m = masks(design)
    effect = np.ones((365, NR, NC, NP))
    effect[m["promo"]] *= 1 + lift
    effect[m["switch"]] *= 1 - cond.switch
    effect[m["dip"]] *= 1 - cond.dip
    routine = np.where(u_discount < ROUTINE_SHARE, ROUTINE_RATE, 0)
    rate = np.where(m["promo"][None], PROMO_RATE, routine)
    units_p = np.maximum(1, np.rint(expected * effect[None])).astype(np.int64)
    units_c = np.maximum(1, np.rint(expected)).astype(np.int64)
    gross_p, net_p = priced(units_p, rate)
    gross_c, net_c = priced(units_c, routine)
    _, net_fixed = priced(units_p, routine)    # the same units at the routine discounts
    promo_lines = m["promo"][None]
    out = {
        "true_delta": (net_p - net_c).sum(axis=(1, 2, 3, 4)) / 100,
        "true_lift": ((gross_p * promo_lines).sum(axis=(1, 2, 3, 4))
                      / (gross_c * promo_lines).sum(axis=(1, 2, 3, 4)) - 1),
        "report_delta": ((net_p - net_fixed) * promo_lines).sum(axis=(1, 2, 3, 4)) / 100,
        "promo_net": (net_p * promo_lines).sum(axis=(1, 2, 3, 4)) / 100,
    }
    # daily totals the analyst sees, in currency units
    g = gross_p.sum(axis=4) / 100              # (n, 365, regions, channels)
    q = net_p.sum(axis=4) / 100
    if design == "holdout":
        r = m["regions"]
        out["a_gross"], out["b_gross"] = g[:, :, r].sum(axis=(2, 3)), g[:, :, ~r].sum(axis=(2, 3))
        out["a_net"], out["b_net"] = q[:, :, r].sum(axis=(2, 3)), q[:, :, ~r].sum(axis=(2, 3))
    else:
        on, off = ONLINE_IX, 1 - ONLINE_IX
        out["a_gross"], out["b_gross"] = g[:, :, :, on].sum(axis=2), g[:, :, :, off].sum(axis=2)
        out["a_net"], out["b_net"] = q[:, :, :, on].sum(axis=2), q[:, :, :, off].sum(axis=2)
    return out


def ols(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """OLS for many outcomes at once: y is (n_obs, n_series). Returns coefficients and SEs."""
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    resid = y - X @ beta
    df = X.shape[0] - X.shape[1]
    s2 = (resid ** 2).sum(axis=0) / df
    se = np.sqrt(np.outer(np.diag(xtx_inv), s2))
    return beta, se, df


def design_matrix(days: np.ndarray, post: bool) -> np.ndarray:
    cols = [np.ones(days.sum()), WEEKEND_DAY[days], PROMO[days]]
    if post:
        cols.append(POST[days])
    return np.column_stack(cols).astype(float)


def estimate(out: dict, design: str) -> dict:
    """Every analyst method on a batch of years. Lifts are exp(beta) - 1 for the promotion week."""
    res = {"report_delta": out["report_delta"]}
    a_g, b_g, a_n, b_n = (out[k].T for k in ("a_gross", "b_gross", "a_net", "b_net"))   # (365, n)
    specs = {"holdout": (PRE | PROMO | POST, True, True)} if design == "holdout" else {
        "ba": (PRE | PROMO, False, False), "did": (PRE | PROMO, True, False),
        "did_year": (np.ones(365, bool), True, True)}
    for name, (days, ratio, post) in specs.items():
        X = design_matrix(days, post)
        y_g = np.log(a_g[days] / b_g[days]) if ratio else np.log(a_g[days])
        y_n = np.log(a_n[days] / b_n[days]) if ratio else np.log(a_n[days])
        bg, sg, df = ols(y_g, X)
        bn, sn, _ = ols(y_n, X)
        t = stats.t.ppf(0.975, df)
        res[f"{name}_lift"] = np.expm1(bg[2])
        res[f"{name}_lo"], res[f"{name}_hi"] = np.expm1(bg[2] - t * sg[2]), np.expm1(bg[2] + t * sg[2])
        # net revenue the promotion added: observed net minus the counterfactual implied by the fit
        delta = (a_n[PROMO] * -np.expm1(-bn[2])).sum(axis=0)
        if post:
            res[f"{name}_post"] = np.expm1(bn[3])
            delta = delta + (a_n[POST] * -np.expm1(-bn[3])).sum(axis=0)
        res[f"{name}_delta"] = delta
    return res


def run_cell(cond: Condition, lift: float, design: str, years: int, seed: tuple) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    parts = []
    for start in range(0, years, CHUNK):
        n = min(CHUNK, years - start)
        out = simulate_years(n, lift, cond, design, rng)
        est = estimate(out, design)
        frame = pd.DataFrame({k: v for k, v in out.items() if np.ndim(v) == 1} | est)
        frame.insert(0, "year", np.arange(start, start + n))
        parts.append(frame)
    df = pd.concat(parts, ignore_index=True)
    df.insert(0, "design", design)
    df.insert(0, "lift", lift)
    df.insert(0, "condition", cond.key)
    return df


def main_grid(years: int, curve_years: int) -> pd.DataFrame:
    frames = []
    for ci, cond in enumerate(CONDITIONS):
        for li, lift in enumerate(sorted(set(LIFTS) | set(CURVE_LIFTS))):
            n = years if lift in LIFTS else curve_years
            for di, design in enumerate(("all", "holdout")):
                frames.append(run_cell(cond, lift, design, n, (20251231, ci, li, di)))
        print(f"  {cond.key} done", flush=True)
    return pd.concat(frames, ignore_index=True)


SENSITIVITY = {
    "surge": [1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5],
    "switch": [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3],
    "dip": [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3],
}


def sensitivity(years: int) -> pd.DataFrame:
    """Vary one condition at a time, at the report's lift of 22%."""
    frames = []
    for si, (field, values) in enumerate(SENSITIVITY.items()):
        for vi, value in enumerate(values):
            cond = Condition(f"{field}={value}", field, **{field: value})
            for di, design in enumerate(("all", "holdout")):
                df = run_cell(cond, PROMO_LIFT - 1, design, years, (20260101, si, vi, di))
                df.insert(0, "value", value)
                df.insert(0, "stressor", field)
                frames.append(df)
    return pd.concat(frames, ignore_index=True)


def ledger() -> dict:
    """The methods applied to the published ledger, and the truth from the generator itself."""
    frame = pd.read_csv(ROOT / "data" / "sales_report.csv", parse_dates=["date"])
    day = frame.groupby(["date", "channel"])[["gross_cents", "net_cents"]].sum().unstack("channel") / 100
    out = {"a_gross": day[("gross_cents", "Online")].to_numpy()[None],
           "b_gross": day[("gross_cents", "Retail")].to_numpy()[None],
           "a_net": day[("net_cents", "Online")].to_numpy()[None],
           "b_net": day[("net_cents", "Retail")].to_numpy()[None],
           "report_delta": np.array([0.0])}
    est = {k: float(v[0]) for k, v in estimate(out, "all").items() if k != "report_delta"}
    raw = list(zip(simulate(), simulate(promotion=False)))
    actual = [price_line(a) for a, _ in raw]
    without = [price_line(b) for _, b in raw]
    # the report's rule: the promotion's units at the discounts the lines would otherwise have had
    fixed = [price_line(dict(a, discount_pct=b["discount_pct"])) for a, b in raw]
    keep = [i for i, (a, b) in enumerate(zip(actual, without)) if a != b]
    changed = [(actual[i], without[i]) for i in keep]
    promo_gross = sum(a["gross_cents"] for a, _ in changed)
    est.update(
        lines=len(changed),
        promo_gross=promo_gross / 100,
        promo_discount=sum(a["discount_cents"] for a, _ in changed) / 100,
        promo_net=sum(a["net_cents"] for a, _ in changed) / 100,
        without_gross=sum(b["gross_cents"] for _, b in changed) / 100,
        without_net=sum(b["net_cents"] for _, b in changed) / 100,
        true_lift=promo_gross / sum(b["gross_cents"] for _, b in changed) - 1,
        true_delta=sum(a["net_cents"] - b["net_cents"] for a, b in changed) / 100,
        report_delta=sum(actual[i]["net_cents"] - fixed[i]["net_cents"] for i in keep) / 100,
        routine_discount=sum(fixed[i]["discount_cents"] for i in keep) / 100,
    )
    return est


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="few years per cell, for a smoke test")
    parser.add_argument("--out", default=str(RESULTS), help="output folder (default: results/)")
    args = parser.parse_args()
    out = Path(args.out)
    if args.quick and out.resolve() == RESULTS.resolve():
        raise SystemExit("--quick would overwrite the published results; pass --out")
    years, curve, sens = (60, 30, 40) if args.quick else (YEARS, CURVE_YEARS, 500)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    (out / "ledger.json").write_text(json.dumps(ledger(), indent=1) + "\n", encoding="utf-8")
    print("ledger done", flush=True)
    grid = main_grid(years, curve)
    grid.to_csv(out / "study_years.csv.gz", index=False, float_format="%.6g",
                compression={"method": "gzip", "mtime": 0})
    sens_df = sensitivity(sens)
    sens_df.to_csv(out / "sensitivity_years.csv.gz", index=False, float_format="%.6g",
                   compression={"method": "gzip", "mtime": 0})
    meta = {"conditions": [asdict(c) for c in CONDITIONS], "lifts": LIFTS, "years": years,
            "curve_lifts": list(CURVE_LIFTS), "curve_years": curve, "sensitivity_years": sens,
            "sensitivity": SENSITIVITY, "treated": TREATED, "break_even": BREAK_EVEN,
            "seconds": round(time.time() - t0)}
    (out / "study_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
