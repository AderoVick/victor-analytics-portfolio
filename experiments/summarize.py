"""Turn the study's simulated years into the tables and numbers the paper reports.

    python experiments/summarize.py

Reads results/study_years.csv.gz, results/sensitivity_years.csv.gz, results/ledger.json
and results/study_meta.json (study.py writes them). Writes results/summary_*.csv and
results/key_numbers.json, which build_paper.py and build_site.py fill into the paper,
brief, README and website.
"""
from __future__ import annotations

import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT))
from experiments.study import BREAK_EVEN, CONDITIONS, LIFTS  # noqa: E402
from src.simulate import PROMO_DISCOUNT, PROMO_LIFT  # noqa: E402

LIFT_METHODS = ("ba", "did", "did_year")
DELTA_METHODS = ("report", "ba", "did", "did_year", "holdout")
MINUS = "\u2212"


def fmt(x: float, d: int = 1) -> str:
    """Round half up (58.5 -> 59), after clearing binary noise such as 58.49999999999999."""
    q = Decimal(f"{float(x):.9f}").quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    text = f"{q:,.{d}f}"
    if float(text.replace(",", "")) == 0:
        text = text.lstrip("-")
    return text.replace("-", MINUS)


def rows_for(d: pd.DataFrame, method: str) -> pd.DataFrame:
    return d[d.design == ("holdout" if method == "holdout" else "all")]


def lift_metrics(d: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (cond, lift), g in d[d.design == "all"].groupby(["condition", "lift"]):
        for m in LIFT_METHODS:
            err = g[f"{m}_lift"] - g.true_lift
            settled = (g[f"{m}_lo"] > BREAK_EVEN) | (g[f"{m}_hi"] < BREAK_EVEN)
            out.append({"condition": cond, "lift": lift, "method": m, "years": len(g),
                        "true_lift": g.true_lift.mean(), "mean_estimate": g[f"{m}_lift"].mean(),
                        "bias": err.mean(), "rmse": np.sqrt((err ** 2).mean()), "sd": g[f"{m}_lift"].std(),
                        "p05": g[f"{m}_lift"].quantile(.05), "p95": g[f"{m}_lift"].quantile(.95),
                        "coverage": ((g[f"{m}_lo"] <= g.true_lift) & (g.true_lift <= g[f"{m}_hi"])).mean(),
                        "width": (g[f"{m}_hi"] - g[f"{m}_lo"]).mean(),
                        "settled": settled.mean()})
    return pd.DataFrame(out)


def decision_metrics(d: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (cond, lift), g in d.groupby(["condition", "lift"]):
        for m in DELTA_METHODS:
            x = rows_for(g, m)
            if x.empty:
                continue
            est = x[f"{m}_delta"]
            truth = x.true_delta
            right = (est > 0) == (truth > 0)
            out.append({"condition": cond, "lift": lift, "method": m, "years": len(x),
                        "true_delta": truth.mean(), "true_paid": (truth > 0).mean(),
                        "mean_estimate": est.mean(), "bias": (est - truth).mean(),
                        "rel_bias": (est - truth).mean() / x.promo_net.mean(),
                        "rmse": np.sqrt(((est - truth) ** 2).mean()), "correct": right.mean(),
                        "promo_net": x.promo_net.mean()})
    return pd.DataFrame(out)


def sensitivity(s: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (stressor, value), g in s.groupby(["stressor", "value"]):
        row = {"stressor": stressor, "value": value}
        for m in DELTA_METHODS:
            x = rows_for(g, m)
            row[f"{m}_correct"] = ((x[f"{m}_delta"] > 0) == (x.true_delta > 0)).mean()
            row[f"{m}_rel_bias"] = (x[f"{m}_delta"] - x.true_delta).mean() / x.promo_net.mean()
            if m in LIFT_METHODS:
                row[f"{m}_lift_bias"] = (x[f"{m}_lift"] - x.true_lift).mean()
        row["true_paid_all"] = (g[g.design == "all"].true_delta > 0).mean()
        row["true_delta_all"] = g[g.design == "all"].true_delta.mean()
        out.append(row)
    return pd.DataFrame(out)


def main() -> None:
    d = pd.read_csv(RESULTS / "study_years.csv.gz")
    s = pd.read_csv(RESULTS / "sensitivity_years.csv.gz")
    ledger = json.loads((RESULTS / "ledger.json").read_text(encoding="utf-8"))
    meta = json.loads((RESULTS / "study_meta.json").read_text(encoding="utf-8"))
    lm, dm, sm = lift_metrics(d), decision_metrics(d), sensitivity(s)
    lm.to_csv(RESULTS / "summary_lift.csv", index=False, float_format="%.6g")
    dm.to_csv(RESULTS / "summary_decision.csv", index=False, float_format="%.6g")
    sm.to_csv(RESULTS / "summary_sensitivity.csv", index=False, float_format="%.6g")

    k: dict[str, str] = {}
    main_lifts = [x for x in LIFTS]
    k["years"] = f"{meta['years']:,}"
    k["curve_years"] = f"{meta['curve_years']:,}"
    k["sens_years"] = f"{meta['sensitivity_years']:,}"
    total = len(d)
    k["years_total"] = f"{total:,}"
    k["sens_total"] = f"{len(s):,}"
    k["report_paid_years"] = str(int((d.report_delta > 0).sum() + (s.report_delta > 0).sum()))
    k["study_seconds"] = str(meta["seconds"])
    k["break_even"] = fmt(100 * BREAK_EVEN, 1)
    k["break_even_list"] = fmt(100 * (1 / (1 - float(PROMO_DISCOUNT)) - 1), 1)
    k["promo_discount"] = fmt(100 * float(PROMO_DISCOUNT), 1)
    k["promo_lift"] = fmt(100 * (PROMO_LIFT - 1), 0)
    # the published ledger
    for key in ("promo_gross", "promo_discount", "promo_net", "without_gross", "without_net", "true_delta",
                "report_delta", "routine_discount"):
        k[f"ledger_{key}"] = fmt(ledger[key], 2)
        k[f"ledger_{key}_abs"] = fmt(abs(ledger[key]), 2)
    k["ledger_lines"] = str(ledger["lines"])
    k["ledger_true_lift"] = fmt(100 * ledger["true_lift"], 1)
    k["ledger_true_pct"] = fmt(100 * ledger["true_delta"] / ledger["without_net"], 1)
    for m in LIFT_METHODS:
        k[f"ledger_{m}_lift"] = fmt(100 * ledger[f"{m}_lift"], 1)
        k[f"ledger_{m}_lo"] = fmt(100 * ledger[f"{m}_lo"], 1)
        k[f"ledger_{m}_hi"] = fmt(100 * ledger[f"{m}_hi"], 1)
        k[f"ledger_{m}_delta"] = fmt(ledger[f"{m}_delta"], 2)
    k["ledger_did_year_post"] = fmt(100 * ledger["did_year_post"], 1)
    # lift metrics and decisions on the main grid
    for _, r in lm.iterrows():
        if r.lift not in main_lifts:
            continue
        p = f"{r.condition}_{r.method}_{round(100 * r.lift)}"
        k[f"bias_{p}"] = fmt(100 * r.bias, 1)
        k[f"rmse_{p}"] = fmt(100 * r.rmse, 1)
        k[f"cov_{p}"] = fmt(100 * r.coverage, 1)
        k[f"width_{p}"] = fmt(100 * r.width, 1)
        k[f"settled_{p}"] = fmt(100 * r.settled, 0)
        k[f"mean_{p}"] = fmt(100 * r.mean_estimate, 1)
    for _, r in dm.iterrows():
        if r.lift not in main_lifts:
            continue
        p = f"{r.condition}_{r.method}_{round(100 * r.lift)}"
        k[f"correct_{p}"] = fmt(100 * r.correct, 1)
        k[f"relbias_{p}"] = fmt(100 * r.rel_bias, 1)
        k[f"truedelta_{p}"] = fmt(r.true_delta, 0)
        k[f"truepaid_{p}"] = fmt(100 * r.true_paid, 0)
        k[f"estdelta_{p}"] = fmt(r.mean_estimate, 0)
        k[f"drmse_{p}"] = fmt(r.rmse, 0)
    # error relative to the size of the true effect: the holdout's truth is smaller (two regions)
    b = dm[(dm.condition == "base") & (dm.lift == round(PROMO_LIFT - 1, 2))].set_index("method")
    rel = {m: b.rmse[m] / abs(b.true_delta[m]) for m in ("did", "holdout")}
    k["relrmse_base_did"] = fmt(rel["did"], 2)
    k["relrmse_base_holdout"] = fmt(rel["holdout"], 2)
    k["relrmse_ratio"] = fmt(rel["holdout"] / rel["did"], 1)
    # true effects by condition at the report's lift
    for cond in CONDITIONS:
        x = dm[(dm.condition == cond.key) & (dm.lift == round(PROMO_LIFT - 1, 2)) & (dm.method == "did")]
        k[f"truedelta_{cond.key}"] = fmt(float(x.true_delta.iloc[0]), 0)
    # break-even lift under each condition: where the mean true effect crosses zero
    curve = dm[dm.method == "did"].sort_values("lift")
    for cond, g in curve.groupby("condition"):
        x, y = g.lift.to_numpy(), g.true_delta.to_numpy()
        up = np.flatnonzero((y[:-1] <= 0) & (y[1:] > 0))
        k[f"breakeven_{cond}"] = fmt(100 * (x[up[0]] - y[up[0]] * (x[up[0] + 1] - x[up[0]])
                                            / (y[up[0] + 1] - y[up[0]])), 1) if up.size else "above 40"
    # decision accuracy away from the break-even zone (true lift at least 5 points from it)
    for (cond, m), g in dm[dm.method != "report"].groupby(["condition", "method"]):
        truth = dm[(dm.condition == cond) & (dm.method == "did")].set_index("lift").true_delta
        x, y = truth.index.to_numpy(), truth.to_numpy()
        up = np.flatnonzero((y[:-1] <= 0) & (y[1:] > 0))
        be = x[up[0]] - y[up[0]] * (x[up[0] + 1] - x[up[0]]) / (y[up[0] + 1] - y[up[0]]) if up.size else np.inf
        far = g[(g.lift - be).abs() >= 0.05]
        k[f"far_{cond}_{m}"] = fmt(100 * far.correct.min(), 0)
    # sensitivity at the report's lift, one point at a time
    for _, r in sm.iterrows():
        v = round(100 * (r.value - (1 if r.stressor == "surge" else 0)))
        p = f"sens_{r.stressor}_{v}"
        k[f"{p}_true"] = fmt(r.true_delta_all, 0)
        for m in DELTA_METHODS:
            k[f"{p}_{m}_correct"] = fmt(100 * r[f"{m}_correct"], 0)
            k[f"{p}_{m}_rel"] = fmt(100 * r[f"{m}_rel_bias"], 1)
            if m in LIFT_METHODS:
                k[f"{p}_{m}_liftbias"] = fmt(100 * r[f"{m}_lift_bias"], 1)
    # where the true effect at the report's lift turns negative
    for stressor in ("switch", "dip"):
        g = sm[sm.stressor == stressor].sort_values("value")
        x, y = g.value.to_numpy(), g.true_delta_all.to_numpy()
        dn = np.flatnonzero((y[:-1] > 0) & (y[1:] <= 0))[0]
        k[f"flip_{stressor}"] = fmt(100 * (x[dn] + y[dn] * (x[dn + 1] - x[dn]) / (y[dn] - y[dn + 1])), 0)
    (RESULTS / "key_numbers.json").write_text(json.dumps(k, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(k)} key numbers")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(lm[lm.lift.isin(main_lifts)].round(4).to_string())
        print(dm[dm.lift.isin(main_lifts)].round(3).to_string())
        print(sm.round(3).to_string())


if __name__ == "__main__":
    main()
