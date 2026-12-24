"""Generate fictional 2025 sales lines. The six original sample lines are separate."""
from datetime import date, timedelta
from itertools import product
from random import Random

from src.etl.sales import CHANNELS, PRODUCTS, REGIONS

# These assumptions create visible variation for an exercise. They are not estimates.
BASE_UNITS = {"Coffee Beans": 18, "Tea Bags": 25, "Mugs": 8}
PRICES = {"Coffee Beans": "6.50", "Tea Bags": "4.00", "Mugs": "8.00"}
SCALE = dict(zip(REGIONS, (1.8, 1.15, 0.96, 0.75)))
ONLINE = dict(zip(REGIONS, (0.62, 0.49, 0.45, 0.36)))
MONTHLY = (0.92, 0.90, 0.98, 1.06, 1.01, 1.02, 1.13, 1.09, 1.05, 1.10, 1.22, 1.43)


def simulate(seed: int = 20250101):
    """One daily sales line for each combination of region, channel and product."""
    rng = Random(seed)
    for day in range(365):
        current = date(2025, 1, 1) + timedelta(days=day)
        weekend = current.weekday() >= 5
        for region, channel, item in product(REGIONS, CHANNELS, PRODUCTS):
            online = channel == "Online"
            mix = ONLINE[region] if online else 1 - ONLINE[region]
            weekly = (1.07 if online else 1.35) if weekend else 1
            gift = 1.6 if item == "Mugs" and current.month == 12 else 1
            level = BASE_UNITS[item] * SCALE[region] * mix * MONTHLY[current.month - 1]
            promo = online and current.month == 11 and current.day >= 24
            discount = "0.125" if promo else ("0.05" if rng.random() < 0.25 else "0.00")
            noise = 0.68 + 0.64 * rng.random()
            units = max(1, round(level * weekly * gift * noise * (1.22 if promo else 1)))
            yield dict(
                date=current.isoformat(), region=region, channel=channel, product=item,
                units=str(units), unit_price=PRICES[item], discount_pct=discount,
            )
