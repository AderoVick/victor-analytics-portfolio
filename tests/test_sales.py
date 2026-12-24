"""Retail data checks, including SQL reconciliation without notebook execution."""
from collections import defaultdict
from contextlib import closing
from datetime import date, timedelta
import csv
import sqlite3

import pytest

from src.etl.sales import REPORT, SOURCE, price_line
from src.pipeline import MEASURES, ROOT, build, read_sales
from src.simulate import simulate


def test_original_sample_still_works():
    lines = read_sales(ROOT / "data/sales_sample.csv")
    assert len(lines) == 6
    assert sum(line["units"] for line in lines) == 590
    assert sum(line["gross_cents"] for line in lines) == 337000
    assert sum(line["net_cents"] for line in lines) == 325280


@pytest.mark.parametrize(
    "price,units,rate,expected",
    [
        ("0.05", "1", "0.10", 1),  # half a cent rounds up
        ("0.05", "2", "0.10", 1),  # rounding per unit would produce two cents
        ("1.00", "1", "0.1249", 12),
        ("1.00", "1", "0.1250", 13),
        ("1.00", "1", "1", 100),
        ("0", "100", "1", 0),
    ],
)
def test_discount_is_rounded_once_at_line_level(price, units, rate, expected):
    source = dict(next(simulate()), units=units, unit_price=price, discount_pct=rate)
    line = price_line(source)
    assert line["discount_cents"] == expected
    assert line["gross_cents"] - expected == line["net_cents"]
    assert "net_cents" not in source


@pytest.mark.parametrize(
    "key,value",
    [
        ("date", "2025-02-29"), ("date", "20250112"), ("date", ""),
        ("region", "MISSING"), ("channel", "Telepathy"), ("product", "Other"),
        ("units", "0"), ("units", "-1"), ("units", "1.5"),
        ("unit_price", "2.333"), ("unit_price", "-8"), ("unit_price", "NaN"),
        ("discount_pct", "-0.1"), ("discount_pct", "10"), ("discount_pct", "1.0001"),
        ("discount_pct", "5%"), ("discount_pct", "0.12345"), ("discount_pct", "Inf"),
    ],
)
def test_reject_invalid_sales(key, value):
    row = next(simulate())
    row[key] = value
    with pytest.raises(ValueError):
        price_line(row)


@pytest.mark.parametrize("source", ["", "date,region\n", ",".join(SOURCE), ",".join((*SOURCE, "units"))])
def test_reject_empty_or_invalid_headers(source, tmp_path):
    path = tmp_path / "raw.csv"
    path.write_text(source, encoding="utf-8")
    with pytest.raises(ValueError):
        read_sales(path)


def test_csv_error_has_line_number(tmp_path):
    path = tmp_path / "broken.csv"
    path.write_text(",".join(SOURCE) + "\n2025-01-01,Nairobi,Online\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Line 2"):
        read_sales(path)


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    out = tmp_path_factory.mktemp("sales")
    totals = build(out)
    with (out / "sales_report.csv").open(newline="", encoding="utf-8") as fh:
        records = csv.DictReader(fh)
        assert tuple(records.fieldnames) == REPORT
        return out, totals, list(records)


def test_reproducible_sales_export(demo):
    path, totals, rows = demo
    assert totals == dict(
        units=100428, gross_cents=55648650, discount_cents=771015, net_cents=54877635,
    )
    assert totals["gross_cents"] - totals["discount_cents"] == totals["net_cents"]
    assert len(rows) == 365 * 4 * 3 * 2
    assert [row["date"] for row in rows] == [
        (date(2025, 1, 1) + timedelta(days=i // 24)).isoformat() for i in range(8760)
    ]
    assert (path / "sales_report.csv").read_text() == (ROOT / "data/sales_report.csv").read_text()


@pytest.mark.parametrize("group", ["month", "region", "channel", "product"])
def test_each_sql_group_matches_export(group, demo):
    path, _, rows = demo
    expected = defaultdict(lambda: [0] * len(MEASURES))
    for row in rows:
        key = row["date"][:7] if group == "month" else row[group]
        for i, field in enumerate(MEASURES):
            expected[key][i] += int(row[field])
    with closing(sqlite3.connect(path / "sales.sqlite3")) as db:
        query = f"SELECT {group}, {', '.join(MEASURES)}, effective_discount FROM sales_by_{group}"
        records = db.execute(query).fetchall()
        assert {key for key, *_ in records} == set(expected)
        for key, *money, rate in records:
            assert expected[key] == money
            assert rate == pytest.approx(money[2] / money[1])
