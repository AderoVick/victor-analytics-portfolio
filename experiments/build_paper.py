"""Fill the paper's numbers and tables from the study's outputs.

    python experiments/build_paper.py [--draft]

Reads paper/paper.template.md and results/ (summarize.py writes it), and writes
paper/paper.md, the version people read on GitHub and the one build_site.py turns into
the web page and PDF, and the key-results block of README.md. Every number comes through
a named placeholder, the same ones the website uses, so the paper cannot drift from the
study. Edit the template, not paper.md.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT))
from experiments.study import CONDITIONS, LIFTS, SENSITIVITY, TREATED  # noqa: E402
from src.etl.sales import REGIONS, price_line  # noqa: E402
from src.simulate import (BASE_UNITS, GIFT, MONTHLY, NOISE, ONLINE, PRICES, PROMO_LIFT,  # noqa: E402
                          ROUTINE_DISCOUNT, ROUTINE_SHARE, SCALE, WEEKEND, simulate)

PAPER_TITLE = ("Did the discount pay? A known-truth test of a retail report's discount scenario and of "
               "promotion estimates from its own sales ledger")
SHORT_TITLE = "Did the discount pay?"
DATE_ISO, DATE_TEXT = "2026-12-31", "31 December 2026"
NAME = "victor-analytics-portfolio"
BASE_URL = f"https://aderovick.github.io/{NAME}/"
REPO_URL = f"https://github.com/AderoVick/{NAME}"
MINUS = "\u2212"
METHOD = {"report": "The report's rule (units held fixed)", "ba": "Before and after (online only)",
          "did": "Online vs retail, five weeks", "did_year": "Online vs retail, full year with an after term",
          "holdout": "Regional holdout (two regions promoted)"}
COND = {c.key: c.label for c in CONDITIONS}
COND_SHORT = {"base": "Report's generator", "busy": "Busy season", "switch": "Channel switching",
              "dip": "Pull-forward dip"}


def fill(template: str, values: dict) -> str:
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"template placeholder {{{{{key}}}}} has no value")
        return str(values[key])

    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def num(x: float, d: int = 2) -> str:
    """Round half up (58.5 -> 59), after clearing binary noise such as 58.49999999999999."""
    q = Decimal(f"{float(x):.9f}").quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    text = f"{q:,.{d}f}"
    if float(text.replace(",", "")) == 0:
        text = text.lstrip("-")  # no "−0" for values that round to zero
    return text.replace("-", MINUS)


def signed(x: float, d: int = 2) -> str:
    text = num(x, d)
    return text if text.startswith(MINUS) or float(text.replace(",", "")) == 0 else "+" + text


def md_table(header, align, rows) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(align) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def table_generator() -> str:
    rows = [["Products (list price; base units a day)",
             "; ".join(f"{p} {PRICES[p]} ({BASE_UNITS[p]})" for p in PRICES)],
            ["Regions (size; online share)",
             "; ".join(f"{r} ×{SCALE[r]:.2f} ({100 * ONLINE[r]:.0f}%)" for r in REGIONS)],
            ["Month factors, January to December", ", ".join(f"{m:.2f}" for m in MONTHLY)],
            ["Weekend factor", f"online ×{WEEKEND['Online']:.2f}, retail ×{WEEKEND['Retail']:.2f}"],
            ["December mugs", f"×{GIFT:.1f}"],
            ["Noise", f"uniform multiplier from {NOISE[0]:.2f} to {NOISE[1]:.2f}, units rounded, at least 1"],
            ["Routine discount",
             f"{100 * float(ROUTINE_DISCOUNT):.0f}% on a random {100 * ROUTINE_SHARE:.0f}% of lines"],
            ["Promotion", f"online, 24 to 30 November 2025: 12.5% off and ×{PROMO_LIFT:.2f} units"]]
    return md_table(["Setting", "Value"], ["---", "---"], rows)


def table_ledger(ledger: dict) -> str:
    rows = [["Truth (the generator with and without the promotion)", num(100 * ledger['true_lift'], 1), "",
             signed(ledger["true_delta"]), "Yes"],
            [METHOD["report"], "not estimated", "", signed(ledger["report_delta"]),
             "Yes" if ledger["report_delta"] > 0 else "No"]]
    for m in ("ba", "did", "did_year"):
        rows.append([METHOD[m], num(100 * ledger[f'{m}_lift'], 1),
                     f"{num(100 * ledger[f'{m}_lo'], 1)} to {num(100 * ledger[f'{m}_hi'], 1)}", signed(ledger[f"{m}_delta"]),
                     "Yes" if ledger[f"{m}_delta"] > 0 else "No"])
    return md_table(["Method", "Lift (%)", "95% interval", "Change in net revenue (CU)", "Paid?"],
                    ["---", "---:", "---:", "---:", "---"], rows)


def table_lift(lm: pd.DataFrame) -> str:
    rows = []
    x = lm[lm.lift.round(2) == round(PROMO_LIFT - 1, 2)]
    for c in CONDITIONS:
        for i, m in enumerate(("ba", "did", "did_year")):
            r = x[(x.condition == c.key) & (x.method == m)].iloc[0]
            rows.append([COND_SHORT[c.key] if i == 0 else "", METHOD[m], num(100 * r.mean_estimate, 1),
                         signed(100 * r.bias, 1), num(100 * r.rmse, 1), num(100 * r.coverage, 1),
                         num(100 * r.settled, 0)])
    return md_table(["Condition", "Method", "Mean estimate (%)", "Bias (points)", "RMSE (points)",
                     "95% interval covers the truth (%)", "Interval excludes break-even (%)"],
                    ["---", "---"] + ["---:"] * 5, rows)


def table_decisions(dm: pd.DataFrame) -> str:
    rows = []
    for c in CONDITIONS:
        g = dm[dm.condition == c.key]
        for i, lift in enumerate(LIFTS):
            h = g[g.lift.round(2) == round(lift, 2)].set_index("method")
            rows.append([COND_SHORT[c.key] if i == 0 else "", f"{100 * lift:.0f}",
                         signed(h.true_delta["did"], 0), signed(h.true_delta["holdout"], 0)]
                        + [num(100 * h.correct[m], 0) for m in ("report", "ba", "did", "did_year", "holdout")])
    return md_table(["Condition", "Lift (%)", "True effect, all regions (CU)", "True effect, holdout (CU)",
                     "Report's rule", "Before and after", "Five weeks", "Full year", "Holdout"],
                    ["---"] + ["---:"] * 8, rows)


def table_sensitivity(sm: pd.DataFrame) -> str:
    show = {"surge": (1.0, 1.1, 1.25, 1.5), "switch": (0.05, 0.1, 0.2, 0.3), "dip": (0.05, 0.1, 0.15, 0.3)}
    label = {"surge": "Surge in the promotion week", "switch": "Retail units lost to online",
             "dip": "Online dip in the two weeks after"}
    rows = []
    for stressor, values in show.items():
        for i, v in enumerate(values):
            r = sm[(sm.stressor == stressor) & (sm.value.round(2) == round(v, 2))].iloc[0]
            strength = 100 * (v - 1) if stressor == "surge" else 100 * v
            rows.append([label[stressor] if i == 0 else "", f"{strength:.0f}%", signed(r.true_delta_all, 0)]
                        + [num(100 * r[f"{m}_correct"], 0) for m in ("report", "ba", "did", "did_year", "holdout")])
    return md_table(["Stressor", "Strength", "True effect (CU)", "Report's rule", "Before and after", "Five weeks",
                     "Full year", "Holdout"], ["---", "---:"] + ["---:"] * 6, rows)


def site_values() -> dict:
    project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
    doi = project.get("paperDoi", "")
    return {
        "paper_title": PAPER_TITLE, "short_title": SHORT_TITLE, "date_iso": DATE_ISO, "date_text": DATE_TEXT,
        "date_slash": DATE_ISO.replace("-", "/"), "base_url": BASE_URL, "repo_url": REPO_URL, "paper_doi": doi,
        "doi_line": f"[DOI {doi}](https://doi.org/{doi}) · " if doi else "",
    }


def app_values() -> dict:
    """The report page's discount scenario at its default ceiling, computed as sales.js does."""
    with open(ROOT / "data" / "sales_report.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    m = re.search(r'id="limit"[^>]*value="(\d+)"|value="(\d+)" id="limit"',
                  (ROOT / "index.html").read_text(encoding="utf-8"))
    limit = int(m.group(1) or m.group(2))
    changed = capped_net = capped_fixed = 0
    promo_lines = 0
    for r in rows:
        gross, disc, net = int(r["gross_cents"]), int(r["discount_cents"]), int(r["net_cents"])
        cap = (gross * limit + 50) // 100
        if cap < disc:
            changed += 1
            capped_net += net
            capped_fixed += gross - cap
            promo_lines += r["discount_pct"] == "0.125"
    if changed != promo_lines:
        raise SystemExit("the default ceiling no longer caps exactly the promotion lines; revise Section 3.1")
    # the published ledger's online net revenue in the promotion week, with and without it
    gap = {}
    for promotion in (True, False):
        for r in simulate(promotion=promotion):
            if r["channel"] == "Online" and r["date"] >= "2025-11-24" and r["date"] <= "2025-11-30":
                gap[r["date"]] = gap.get(r["date"], 0) + (1 if promotion else -1) * price_line(r)["net_cents"]
    return {"app_limit": str(limit), "app_changed": str(changed),
            "gap_min": num(min(gap.values()) / 100, 0), "gap_max": num(max(gap.values()) / 100, 0),
            "app_delta": num((capped_fixed - capped_net) / 100),
            "app_breakeven": num(100 * (1 - capped_net / capped_fixed), 1),
            "app_true_loss": num(100 * (1 - 1 / PROMO_LIFT), 1),
            "lines_total": f"{len(rows):,}"}


def generator_values() -> dict:
    return {"routine_share": f"{100 * ROUTINE_SHARE:.0f}", "routine_rate": f"{100 * float(ROUTINE_DISCOUNT):.0f}",
            "routine_avg": f"{100 * ROUTINE_SHARE * float(ROUTINE_DISCOUNT):.2f}",
            "treated": " and ".join(TREATED), "control": " and ".join(r for r in REGIONS if r not in TREATED),
            "sens_surge_values": ", ".join(f"{100 * (v - 1):.0f}" for v in SENSITIVITY["surge"]),
            "sens_switch_values": ", ".join(f"{100 * v:.0f}" for v in SENSITIVITY["switch"]),
            "busy_sd": f"{CONDITIONS[1].shock_sd:.2f}", "busy_phi": f"{CONDITIONS[1].shock_phi:.1f}",
            "busy_surge": f"{100 * (CONDITIONS[1].surge - 1):.0f}", "switch_share": f"{100 * CONDITIONS[2].switch:.0f}",
            "dip_share": f"{100 * CONDITIONS[3].dip:.0f}"}


def paper_values() -> dict:
    k = json.loads((RESULTS / "key_numbers.json").read_text(encoding="utf-8"))
    ledger = json.loads((RESULTS / "ledger.json").read_text(encoding="utf-8"))
    lm = pd.read_csv(RESULTS / "summary_lift.csv")
    dm = pd.read_csv(RESULTS / "summary_decision.csv")
    sm = pd.read_csv(RESULTS / "summary_sensitivity.csv")
    v = dict(k)
    v.update(site_values())
    v.update(app_values())
    v.update(generator_values())
    v.update(ledger_report_miss=num(ledger["true_delta"] - ledger["report_delta"]),
             correct_busy_ba_0_wrong=num(100 - float(k["correct_busy_ba_0"]), 1))
    v.update(table_generator_md=table_generator(), table_ledger_md=table_ledger(ledger),
             table_lift_md=table_lift(lm), table_decisions_md=table_decisions(dm),
             table_sensitivity_md=table_sensitivity(sm))
    for key in list(v):
        if isinstance(v[key], str) and v[key].startswith(MINUS):
            v[f"{key}_abs"] = v[key][1:]
    checks(ledger, lm, dm, sm, k)
    return v


def checks(ledger, lm, dm, sm, k) -> None:
    """Stop the build if a sentence in the paper no longer matches the results."""
    fixed = Decimal(str(ledger["routine_discount"])) - Decimal(str(ledger["promo_discount"]))
    if fixed != Decimal(str(ledger["report_delta"])):
        raise SystemExit("fixed-volume revenue change must equal routine discounts less promotional discounts")
    if not ledger["report_delta"] < 0 < ledger["true_delta"]:
        raise SystemExit("the report's rule no longer gets the ledger's sign wrong; revise the abstract and 5.1")
    if not all(ledger[f"{m}_delta"] > 0 and ledger[f"{m}_lo"] > float(k["break_even"]) / 100
               for m in ("ba", "did", "did_year")):
        raise SystemExit("a ledger method no longer says the promotion paid beyond doubt; revise 5.1")
    if (dm[dm.method == "report"].mean_estimate >= 0).any():
        raise SystemExit("the report's rule said a promotion paid somewhere; revise 5.3")
    a = lm[lm.lift.round(2) == 0.22].set_index(["condition", "method"])
    for c in ("base", "busy", "dip"):
        for m in ("did", "did_year"):
            if abs(a.bias[(c, m)]) > 0.005 or abs(a.coverage[(c, m)] - 0.95) > 0.02:
                raise SystemExit(f"{c}/{m}: the channel comparison is no longer unbiased with nominal coverage")
    if not (a.bias[("busy", "ba")] > 0.2 and a.bias[("switch", "did")] > 0.1 and a.bias[("switch", "did_year")] > 0.1):
        raise SystemExit("the biases of 5.2 changed; revise the text")
    if not 0.01 < a.bias[("base", "ba")] < 0.04:
        raise SystemExit("before and after no longer overstates the base lift by 1 to 4 points; revise 5.2")
    if not 0.4 < a.settled[("base", "did")] < 0.75:
        raise SystemExit("the share of settled years at 22% moved; revise 5.2")
    d = dm[dm.lift.round(2) == 0.22].set_index(["condition", "method"])
    if not (d.correct[("dip", "ba")] < 0.05 and d.correct[("dip", "did")] < 0.05
            and d.correct[("dip", "did_year")] > 0.99 and d.correct[("switch", "did")] < 0.05):
        raise SystemExit("the decisions of 5.3 changed; revise the text")
    if not (d.rmse[("base", "holdout")] > 2.5 * d.rmse[("base", "did")]
            and d.rmse[("base", "did_year")] > 1.7 * d.rmse[("base", "did")]):
        raise SystemExit("the precision ordering of 5.3 changed; revise the text")
    if not (sm.holdout_rel_bias.abs() < 0.02).all():
        raise SystemExit("the holdout is no longer unbiased in every sensitivity run; revise 5.4")
    if k["report_paid_years"] != "0":
        raise SystemExit("the report's rule said a promotion paid in some simulated year; revise 5.1")
    c = dm[dm.lift.round(2) >= 0.2].set_index(["condition", "method"]).correct
    if not (c[("dip", "ba")].max() < 0.05 and c[("dip", "did")].max() < 0.05):
        raise SystemExit("from a 20% lift, the dip no longer fools the promotion-week methods; revise 5.3")
    c = dm[dm.lift.round(2).between(0.06, 0.22)].set_index(["condition", "method"]).correct
    if not (c[("switch", "did")].max() < 0.5 and c[("switch", "did_year")].max() < 0.5):
        raise SystemExit("switching no longer fools the channel comparisons from 6% to 22%; revise Figure 3's text")
    c = dm[dm.lift.round(2) < 0.128].set_index(["condition", "method"]).correct
    if c[("busy", "ba")].max() > 0.075:
        raise SystemExit("busy-season before and after is right more than 7% of the time below break-even")
    if k["breakeven_dip"] != "above 40":
        raise SystemExit("the dip condition now breaks even within the lifts shown; revise 5.3")


README_RESULTS = """A known-truth study re-ran the report's own sales generator for {{years_total}} simulated years, with and without the November promotion, and scored the report's discount scenario and four ways of measuring the promotion from the sales ledger against the true effect.

| Method | Lift estimated from the published ledger | Change in net revenue it reports | Right about whether a 22% lift paid (report's generator / busy season / channel switching / pull-forward dip) |
|---|---:|---:|---:|
| Truth | {{ledger_true_lift}}% | +{{ledger_true_delta}} | |
| The report's rule (units held fixed) | not estimated | {{ledger_report_delta}} | {{correct_base_report_22}}% / {{correct_busy_report_22}}% / {{correct_switch_report_22}}% / {{correct_dip_report_22}}% |
| Before and after | {{ledger_ba_lift}}% | +{{ledger_ba_delta}} | {{correct_base_ba_22}}% / {{correct_busy_ba_22}}% / {{correct_switch_ba_22}}% / {{correct_dip_ba_22}}% |
| Online vs retail, five weeks | {{ledger_did_lift}}% | +{{ledger_did_delta}} | {{correct_base_did_22}}% / {{correct_busy_did_22}}% / {{correct_switch_did_22}}% / {{correct_dip_did_22}}% |
| Online vs retail, full year | {{ledger_did_year_lift}}% | +{{ledger_did_year_delta}} | {{correct_base_did_year_22}}% / {{correct_busy_did_year_22}}% / {{correct_switch_did_year_22}}% / {{correct_dip_did_year_22}}% |
| Regional holdout | (design not run) | | {{correct_base_holdout_22}}% / {{correct_busy_holdout_22}}% / {{correct_switch_holdout_22}}% / {{correct_dip_holdout_22}}% |

* **The report's constant-volume logic gets the promotion's sign wrong.** At its default setting, the scenario says a {{app_limit}}% cap on the promotion's discount would have added {{app_delta}} in net revenue; compared with routine discounts on the same units, the same logic says the November promotion cost {{ledger_report_delta_abs}}. In the generator, the promotion added {{ledger_true_delta}}. A rule that holds units fixed can never find that a discount paid.
* **Comparing online with retail recovered the lift, until customers switched channels.** Under busy-season shocks, which hit both channels alike in this generator, the channel comparison stayed nearly unbiased while before-and-after overstated the lift by {{bias_busy_ba_22}} points. When retail lost {{switch_share}}% of its units to the promotion, the channel comparison overstated the lift by {{bias_switch_did_22}} points and said the promotion paid in almost every year. It did not.
* **Only methods that look past the promotion week caught a pull-forward dip.** With online sales {{dip_share}}% lower for two weeks afterwards, the promotion lost money at every lift studied. At the report's {{promo_lift}}% lift, the full-year comparison with an after term and the regional holdout said so in nearly every year; before and after and the five-week comparison, which stop at the promotion week, said it paid.
* **A holdout is the robust design, but one promotion week in two regions is not enough.** Promoting in two regions only stayed close to the truth under every condition studied, but its error was nearly three times that of the five-week channel comparison. In the baseline condition at the report's lift, it was right about whether the promotion paid in {{correct_base_holdout_22}}% of years.

The report now asks how many units a capped line would lose and shows the loss at which a discount ceiling stops raising net revenue. All data are synthetic."""


def fill_readme(values: dict) -> None:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- key-results:start -->).*?(<!-- key-results:end -->)", re.S)
    if not pattern.search(text):
        raise SystemExit("README.md is missing the key-results markers")
    body = fill(README_RESULTS, values)
    text = pattern.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text, count=1)
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    src = (ROOT / "paper" / "paper.template.md").read_text(encoding="utf-8")
    values = paper_values()
    fill_readme(values)
    out = fill(src, values)
    left = re.findall(r"\{\{\w+\}\}|\[\[CHECK[^\]]*\]\]", out)
    if left and "--draft" not in sys.argv:
        raise SystemExit(f"unfilled placeholders or unchecked claims: {sorted(set(left))}")
    banner = ("<!-- Generated by experiments/build_paper.py from paper/paper.template.md and results/. "
              "Edit the template, not this file. -->\n")
    out = re.sub(r"\A(---\n.*?\n---\n)", lambda m: m.group(1) + banner, out, flags=re.S)
    (ROOT / "paper" / "paper.md").write_text(out, encoding="utf-8", newline="\n")
    body = re.sub(r"\A---\n.*?\n---\n", "", out, flags=re.S)
    body = body.split("## References")[0]
    print("paper/paper.md written,", len(out.split()), "words in all,", len(body.split()), "before the references")


if __name__ == "__main__":
    main()
