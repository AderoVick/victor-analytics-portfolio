"""Rebuild the browser report and SQLite sales database from the same rows."""
from contextlib import closing
import csv
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from src.etl.sales import REPORT, price_line, read_sales
from src.simulate import simulate

__all__ = ["build", "read_sales"]
ROOT = Path(__file__).resolve().parents[1]
MEASURES = ("units", "gross_cents", "discount_cents", "net_cents")
GROUPS = ("region", "product", "channel", "month")


def write_database(path, rows, totals):
    """Verify each SQL summary independently against Python before publishing files."""
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("""
            CREATE TABLE sales (
                date TEXT NOT NULL, region TEXT NOT NULL, channel TEXT NOT NULL,
                product TEXT NOT NULL, units INTEGER NOT NULL CHECK (units > 0),
                unit_price TEXT NOT NULL, discount_pct TEXT NOT NULL,
                gross_cents INTEGER NOT NULL CHECK (gross_cents >= 0),
                discount_cents INTEGER NOT NULL CHECK (discount_cents BETWEEN 0 AND gross_cents),
                net_cents INTEGER NOT NULL CHECK (net_cents = gross_cents - discount_cents),
                PRIMARY KEY (date, region, channel, product)
            )
        """)
        params = ", ".join(":" + key for key in REPORT)
        conn.executemany(f"INSERT INTO sales VALUES ({params})", rows)
        conn.executescript((ROOT / "sql/sales_rollups.sql").read_text(encoding="utf-8"))
        sums = ", ".join(f"SUM({field})" for field in MEASURES)
        for group in GROUPS:
            values = conn.execute(f"SELECT {sums} FROM sales_by_{group}").fetchone()
            if dict(zip(MEASURES, values)) != totals:
                raise ValueError(f"{group} totals failed reconciliation")
        conn.commit()


def build(output_dir: str | Path = ROOT / "data") -> dict:
    """Create only sales_report.csv and sales.sqlite3 under the chosen folder."""
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    rows = [price_line(row) for row in simulate()]
    totals = {key: sum(row[key] for row in rows) for key in MEASURES}
    with TemporaryDirectory(dir=folder) as stage:
        database = Path(stage) / "sales.sqlite3"
        report = Path(stage) / "sales_report.csv"
        write_database(database, rows, totals)
        with report.open("w", newline="", encoding="utf-8") as fh:
            out = csv.DictWriter(fh, fieldnames=REPORT, lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
        for artifact in (database, report):
            artifact.replace(folder / artifact.name)
    return totals


if __name__ == "__main__":
    print(build())
