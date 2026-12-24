"""Validate retail sales lines without passing money through floating point."""
import csv
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re

SOURCE = ("date", "region", "channel", "product", "units", "unit_price", "discount_pct")
REPORT = (*SOURCE, "gross_cents", "discount_cents", "net_cents")
REGIONS = ("Nairobi", "Mombasa", "Kisumu", "Eldoret")
CHANNELS = ("Online", "Retail")
PRODUCTS = ("Coffee Beans", "Tea Bags", "Mugs")


def price_line(row: dict) -> dict:
    """Return a new priced record for a seven-field source line."""
    if set(row) != set(SOURCE) or any(not isinstance(v, str) or not v.strip() for v in row.values()):
        raise ValueError("Expected seven nonempty fields")
    row = {k: v.strip() for k, v in row.items()}
    if date.fromisoformat(row["date"]).isoformat() != row["date"]:
        raise ValueError("Use YYYY-MM-DD dates")
    for key, labels in (("region", REGIONS), ("channel", CHANNELS), ("product", PRODUCTS)):
        if row[key] not in labels:
            raise ValueError(f"Unknown {key}: {row[key]}")
    if not re.fullmatch(r"[1-9][0-9]{0,5}", row["units"]):
        raise ValueError("Expected whole units in 1–999999")
    if not re.fullmatch(r"(0|[1-9][0-9]{0,5})(\.[0-9]{1,2})?", row["unit_price"]):
        raise ValueError("Expected nonnegative unit_price below 1000000 with at most two decimals")
    if not re.fullmatch(r"(0|1)(\.[0-9]{1,4})?", row["discount_pct"]):
        raise ValueError("Expected a discount_pct fraction with up to four decimals")
    discount = Decimal(row["discount_pct"])
    if discount > 1:
        raise ValueError("discount_pct must be between 0 and 1")
    row["units"] = int(row["units"])
    cents = int(100 * Decimal(row["unit_price"]))
    gross = cents * row["units"]
    saved = int((gross * discount).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return dict(row, gross_cents=gross, discount_cents=saved, net_cents=gross - saved)


def read_sales(path: str | Path) -> list[dict]:
    """Read original-format rows. Equal lines may represent separate purchases."""
    result = []
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, strict=True)
        if len(reader.fieldnames or []) != len(SOURCE) or set(reader.fieldnames) != set(SOURCE):
            raise ValueError("Use the seven original sales columns with no duplicates")
        for row in reader:
            try:
                result.append(price_line(row))
            except ValueError as error:
                raise ValueError(f"Line {reader.line_num}: {error}") from error
    if not result:
        raise ValueError("Sales data cannot be empty")
    return result
