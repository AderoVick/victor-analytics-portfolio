"""Draw the paper's figures from results/ and the report's own ledger.

    python experiments/make_figures.py

Writes figures/fig1_ledger.png ... fig4_sensitivity.png. The truth is solid ink and the
report's rule is a dashed grey reference; the four ways of reading the ledger take the
first four categorical slots in a fixed order (before and after blue, five-week
difference in differences orange, full-year difference in differences aqua, regional
holdout yellow). Text stays in the two ink greys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.study import BREAK_EVEN, CONDITIONS  # noqa: E402
from src.etl.sales import price_line  # noqa: E402
from src.simulate import PROMO_LIFT, simulate  # noqa: E402

RESULTS, FIGURES = ROOT / "results", ROOT / "figures"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, AXIS, REF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#8a8a8a"
COLOR = {"report": REF, "ba": BLUE, "did": ORANGE, "did_year": AQUA, "holdout": YELLOW}
LABEL = {"report": "The report's rule (units fixed)", "ba": "Before and after",
         "did": "Online vs retail, five weeks", "did_year": "Online vs retail, full year",
         "holdout": "Regional holdout"}
SHORT = {"base": "Report's generator", "busy": "Busy season", "switch": "Channel switching",
         "dip": "Pull-forward dip"}
METHODS = ("report", "ba", "did", "did_year", "holdout")
LW = 1.8

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": AXIS, "axes.linewidth": .8, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "legend.fontsize": 8.5, "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "savefig.dpi": 200, "figure.dpi": 100,
})


def save(fig, name: str) -> None:
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / name, bbox_inches="tight", facecolor="white", metadata={"Software": None})
    plt.close(fig)
    print("wrote figures/" + name)


def style(method: str) -> dict:
    if method == "report":
        return {"color": REF, "lw": LW, "ls": (0, (4, 2.5))}
    return {"color": COLOR[method], "lw": LW}


def daily_online_net(promotion: bool) -> pd.Series:
    rows = [price_line(r) for r in simulate(promotion=promotion)]
    frame = pd.DataFrame(rows)
    frame = frame[frame.channel == "Online"]
    return frame.groupby(pd.to_datetime(frame.date)).net_cents.sum() / 100


def fig1_ledger() -> None:
    """The published ledger with its counterfactual, and the report's answer against the truth."""
    ledger = json.loads((RESULTS / "ledger.json").read_text(encoding="utf-8"))
    actual, without = daily_online_net(True), daily_online_net(False)
    window = slice("2025-10-20", "2025-12-14")
    a, w = actual[window], without[window]
    promo = a.index[(a.index >= "2025-11-24") & (a.index <= "2025-11-30")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.1), gridspec_kw={"width_ratios": [1.35, 1]})
    ax1.axvspan(promo[0] - pd.Timedelta(hours=12), promo[-1] + pd.Timedelta(hours=12), color="#f3efe9", lw=0)
    ax1.plot(a.index, a.values, color=INK, lw=LW, label="Online net revenue (the ledger)")
    ax1.plot(promo, w[promo].values, color=INK2, lw=LW, ls=(0, (2, 2)), label="Same days without the promotion")
    ax1.text(promo[0], ax1.get_ylim()[1], "promotion\nweek", color=INK2, fontsize=8, va="top", ha="left")
    ax1.set_ylabel("Net revenue per day (CU)")
    ax1.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0, interval=2))
    ax1.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax1.set_title("a  Online sales around the promotion")
    ax1.legend(loc="upper center", bbox_to_anchor=(.5, -.13), ncol=1)

    dm = pd.read_csv(RESULTS / "summary_decision.csv")
    # the x axis is the lift set in the generator; whole units put the crossing slightly below 12.9%
    be = float(json.loads((RESULTS / "key_numbers.json").read_text(encoding="utf-8"))["breakeven_base"])
    base = dm[dm.condition == "base"]
    truth = base[base.method == "did"].sort_values("lift")
    report = base[base.method == "report"].sort_values("lift")
    ax2.axhline(0, color=AXIS, lw=1)
    ax2.axvline(be, color=AXIS, lw=1, ls=(0, (3, 3)))
    ax2.plot(100 * truth.lift, truth.true_delta, color=INK, lw=LW, label="True effect (mean of simulated years)")
    ax2.plot(100 * report.lift, report.mean_estimate, label="The report's rule", **style("report"))
    lift = 100 * (PROMO_LIFT - 1)
    ax2.plot(lift, ledger["true_delta"], "o", color=INK, ms=6.5, mec="white", mew=1, zorder=5)
    ax2.plot(lift, ledger["report_delta"], "o", color=REF, ms=6.5, mec="white", mew=1, zorder=5)
    ax2.annotate(f"+{ledger['true_delta']:,.2f}", (lift, ledger["true_delta"]), xytext=(6, -12),
                 textcoords="offset points", fontsize=8, color=INK)
    ax2.annotate(f"\u2212{-ledger['report_delta']:,.2f}", (lift, ledger["report_delta"]), xytext=(4, 7),
                 textcoords="offset points", fontsize=8, color=INK2)
    ax2.text(be + .6, ax2.get_ylim()[1], f"break-even\n{be:.1f}%", color=INK2,
             fontsize=8, va="top")
    ax2.set_xlabel("Lift set in the generator (%)")
    ax2.set_ylabel("Change in net revenue (CU)")
    ax2.set_title("b  What the promotion added")
    ax2.legend(loc="upper center", bbox_to_anchor=(.5, -.2), ncol=1)
    fig.tight_layout(w_pad=2.5)
    save(fig, "fig1_ledger.png")


def fig2_lift() -> None:
    """Lift estimates at the report's lift, by condition and method: mean and 5-95% range."""
    lm = pd.read_csv(RESULTS / "summary_lift.csv")
    x = lm[np.isclose(lm.lift, round(PROMO_LIFT - 1, 2))]
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    methods = ("ba", "did", "did_year")
    for i, cond in enumerate(CONDITIONS):
        for j, m in enumerate(methods):
            r = x[(x.condition == cond.key) & (x.method == m)].iloc[0]
            y = i + (j - 1) * 0.22
            ax.plot([100 * r.p05, 100 * r.p95], [y, y], color=COLOR[m], lw=2.4, solid_capstyle="round")
            ax.plot(100 * r.mean_estimate, y, "o", color=COLOR[m], ms=7, mec="white", mew=1.2, zorder=4,
                    label=LABEL[m] if i == 0 else None)
    ax.axvline(100 * (PROMO_LIFT - 1), color=INK, lw=1.3)
    ax.axvline(100 * BREAK_EVEN, color=REF, lw=1.2, ls=(0, (3, 3)))
    ax.text(100 * (PROMO_LIFT - 1) + .6, -0.62, f"nominal lift {100 * (PROMO_LIFT - 1):.0f}%", color=INK, fontsize=8)
    ax.text(100 * BREAK_EVEN - .6, -0.62, f"break-even {100 * BREAK_EVEN:.1f}%", color=INK2, fontsize=8,
            ha="right")
    ax.set_xlim(0, None)
    ax.set_yticks(range(len(CONDITIONS)), [SHORT[c.key] for c in CONDITIONS])
    ax.set_ylim(len(CONDITIONS) - .5, -.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Estimated lift in promoted online sales (%): mean and 5th to 95th percentile of 1,000 years")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.2), ncol=3)
    save(fig, "fig2_lift.png")


def fig3_decisions() -> None:
    """Share of simulated years in which each method gets the sign of the net effect right."""
    dm = pd.read_csv(RESULTS / "summary_decision.csv")
    k = json.loads((RESULTS / "key_numbers.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.4), sharex=True, sharey=True)
    for ax, cond in zip(axes.flat, CONDITIONS):
        g = dm[dm.condition == cond.key]
        be = k[f"breakeven_{cond.key}"]
        if be.replace(".", "").isdigit():
            ax.axvline(float(be), color=AXIS, lw=1, ls=(0, (3, 3)))
            ax.text(float(be) + 1.4, 35, f"true break-even\n{be}%", color=INK2, fontsize=7.5, va="center")
        else:
            ax.text(22, 62, "the promotion loses\nmoney at every lift shown", color=INK2, fontsize=7.5,
                    va="center")
        for m in METHODS:
            h = g[g.method == m].sort_values("lift")
            ax.plot(100 * h.lift, 100 * h.correct, label=LABEL[m], **style(m))
        ax.set_title(SHORT[cond.key])
        ax.set_ylim(-3, 103)
        ax.set_yticks([0, 25, 50, 75, 100])
    for ax in axes[1]:
        ax.set_xlabel("Lift set in the generator (%)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Years with the right answer (%)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5, -.06), ncol=3)
    fig.tight_layout(h_pad=1.6)
    save(fig, "fig3_decisions.png")


def fig4_sensitivity() -> None:
    """Mean error of each method's net-effect answer as one condition is strengthened."""
    sm = pd.read_csv(RESULTS / "summary_sensitivity.csv")
    k = json.loads((RESULTS / "key_numbers.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.2), sharey=True)
    titles = {"surge": "Promotion-week surge", "switch": "Retail lost to online", "dip": "Online dip afterwards"}
    for ax, stressor in zip(axes, ("surge", "switch", "dip")):
        g = sm[sm.stressor == stressor].sort_values("value")
        x = 100 * (g.value - (1 if stressor == "surge" else 0))
        ax.axhline(0, color=AXIS, lw=1)
        if stressor in ("switch", "dip"):
            flip = float(k[f"flip_{stressor}"])
            ax.axvspan(flip, x.max() + 1, color="#f3efe9", lw=0)
            ax.text(flip + .5, 58, "truly loses\nmoney", color=INK2, fontsize=7.5, va="top")
        for m in METHODS:
            ax.plot(x, 100 * g[f"{m}_rel_bias"], label=LABEL[m], **style(m))
        ax.set_title(titles[stressor])
        ax.set_xlabel("Strength (%)")
        ax.set_xlim(x.min() - 1, x.max() + 1)
    axes[0].set_ylabel("Mean error, % of promotion-week net")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5, -.12), ncol=3)
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig4_sensitivity.png")


def main() -> None:
    fig1_ledger()
    fig2_lift()
    fig3_decisions()
    fig4_sensitivity()


if __name__ == "__main__":
    main()
