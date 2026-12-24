"""Execute each notebook without Jupyter and check the numbers against the CSV."""

import csv
import json
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]


def execute(name):
    notebook = json.loads((ROOT / "notebooks" / name).read_text(encoding="utf-8"))
    namespace = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            source = "".join(cell["source"])
            exec(compile(source, f"{name}/{cell['id']}", "exec"), namespace)
    return namespace


@pytest.fixture(params=[ROOT, ROOT / "notebooks"], ids=["root", "notebook-directory"])
def sales_lines(request, monkeypatch):
    monkeypatch.chdir(request.param)
    monkeypatch.setattr(plt, "show", lambda: plt.gcf().canvas.draw())
    with (ROOT / "data" / "sales_report.csv").open(encoding="utf-8", newline="") as stream:
        yield list(csv.DictReader(stream))
    plt.close("all")


def test_exploration_reconciles(sales_lines):
    scope = execute("01_explore_sales.ipynb")
    gross = sum(int(row["gross_cents"]) for row in sales_lines)
    net = sum(int(row["net_cents"]) for row in sales_lines)
    assert scope["effective_rate"] == pytest.approx((gross - net) / gross)
    assert scope["regions"].net_cents.sum() == net
    assert len(scope["bridge"]) == 11
    assert scope["regions"].net_share.sum() == pytest.approx(1.0)


def test_discount_scenario(sales_lines):
    scope = execute("02_viz_quickstart.ipynb")
    original = sum(int(row["net_cents"]) for row in sales_lines)
    assert scope["original"] == original
    assert 0 < scope["break_even_loss"] < 1
    assert scope["revised"] * (1 - scope["break_even_loss"]) == pytest.approx(original)
    apply_cap, sales = scope["apply_cap"], scope["sales"]
    assert apply_cap(sales, 100).recovered_cents.sum() == 0
    assert apply_cap(sales, 0).revised_net_cents.equals(sales.gross_cents)
    assert apply_cap(sales, 5).recovered_cents.sum() == scope["revised"] - original
    assert len(scope["fig"].axes) == 2
    assert len(scope["top"].patches) == 24
    with pytest.raises(ValueError):
        apply_cap(sales, 101)
