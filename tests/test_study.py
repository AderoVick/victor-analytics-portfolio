"""Checks on the known-truth study: the counterfactual, the fast generator and the estimators."""
import csv
from random import Random

import numpy as np
import pandas as pd
import pytest

from experiments import study
from src.etl.sales import price_line
from src.pipeline import ROOT
from src.simulate import PROMO_LIFT, SEED, simulate


def test_default_ledger_is_unchanged():
    """The promotion switch must not move a single published line."""
    with open(ROOT / "data" / "sales_report.csv", newline="", encoding="utf-8") as f:
        published = list(csv.DictReader(f))
    generated = [price_line(r) for r in simulate()]
    assert len(published) == len(generated) == 8760
    assert all({k: str(v) for k, v in g.items()} == p for g, p in zip(generated, published))


def test_counterfactual_changes_only_the_promotion_lines():
    actual, without = list(simulate()), list(simulate(promotion=False))
    changed = [(a, b) for a, b in zip(actual, without) if a != b]
    assert len(changed) == 4 * 3 * 7
    assert {a["date"] for a, _ in changed} == {f"2025-11-{d}" for d in range(24, 31)}
    assert {a["channel"] for a, _ in changed} == {"Online"}
    assert all(a["discount_pct"] == "0.125" and b["discount_pct"] in ("0.05", "0.00") for a, b in changed)
    ratio = sum(int(a["units"]) for a, _ in changed) / sum(int(b["units"]) for _, b in changed)
    assert ratio == pytest.approx(PROMO_LIFT, abs=0.01)


def replayed_draws():
    """The uniform draws src.simulate makes, in the fast generator's array layout."""
    rng, spare = Random(SEED), Random(SEED + 1)
    promo = study.masks("all")["promo"]
    u_discount = np.zeros((1, 365, 4, 2, 3))
    u_noise = np.zeros_like(u_discount)
    for idx in np.ndindex(365, 4, 2, 3):
        u_discount[(0, *idx)] = (spare if promo[idx] else rng).random()
        u_noise[(0, *idx)] = rng.random()
    return u_discount, u_noise


def test_fast_generator_reproduces_the_published_ledger():
    out = study.simulate_years(1, PROMO_LIFT - 1, study.CONDITIONS[0], "all", np.random.default_rng(0),
                               draws=replayed_draws())
    ledger = pd.read_csv(ROOT / "data" / "sales_report.csv")
    for field, key in (("gross_cents", "gross"), ("net_cents", "net")):
        day = ledger.groupby(["date", "channel"])[field].sum().unstack() / 100
        assert np.allclose(out[f"a_{key}"][0], day["Online"].to_numpy())
        assert np.allclose(out[f"b_{key}"][0], day["Retail"].to_numpy())


def test_paired_truth_matches_the_counterfactual_generator():
    out = study.simulate_years(1, PROMO_LIFT - 1, study.CONDITIONS[0], "all", np.random.default_rng(0),
                               draws=replayed_draws())
    ledger = study.ledger()
    for key in ("true_lift", "true_delta", "report_delta", "promo_net"):
        assert out[key][0] == pytest.approx(ledger[key], abs=1e-9)
    assert ledger["true_delta"] == pytest.approx(ledger["promo_net"] - ledger["without_net"])
    # the report's rule misses exactly the net revenue of the extra units
    assert ledger["report_delta"] == pytest.approx(-(ledger["promo_discount"] - ledger["routine_discount"]))
    assert ledger["report_delta"] < 0 < ledger["true_delta"]


def test_ols_matches_least_squares():
    rng = np.random.default_rng(1)
    X = study.design_matrix(np.ones(365, bool), post=True)
    y = rng.normal(size=(365, 3))
    beta, se, df = study.ols(y, X)
    assert np.allclose(beta, np.linalg.lstsq(X, y, rcond=None)[0])
    assert df == 365 - 4 and (se > 0).all()


@pytest.mark.parametrize("lift", [0.0, 0.22])
def test_estimators_recover_a_noise_free_lift(lift):
    base = np.linspace(100, 200, 365)[None]
    online = base * np.where(study.PROMO, 1 + lift, 1)
    out = {"a_gross": online, "b_gross": base, "a_net": online * 0.9, "b_net": base * 0.9,
           "report_delta": np.zeros(1)}
    est = study.estimate(out, "all")
    for method in ("did", "did_year"):
        assert est[f"{method}_lift"][0] == pytest.approx(lift)
    # the net effect is the observed promotion-week net minus the same days without the lift
    expected = (online[0, study.PROMO] * 0.9 * (1 - 1 / (1 + lift))).sum()
    assert est["did_delta"][0] == pytest.approx(expected)


def test_holdout_design_treats_two_regions_only():
    m = study.masks("holdout")
    assert m["regions"].sum() == 2
    assert m["promo"].sum() == 7 * 2 * 3
