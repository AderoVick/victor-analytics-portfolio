"""Generate fictional 2025 sales lines. The six original sample lines are separate."""
from datetime import date, timedelta
from itertools import product
from random import Random

from src.etl.sales import CHANNELS, PRODUCTS, REGIONS

# These assumptions create visible variation for an exercise. They are not estimates.
SEED = 20250101
BASE_UNITS = {"Coffee Beans": 18, "Tea Bags": 25, "Mugs": 8}
PRICES = {"Coffee Beans": "6.50", "Tea Bags": "4.00", "Mugs": "8.00"}
SCALE = dict(zip(REGIONS, (1.8, 1.15, 0.96, 0.75)))
ONLINE = dict(zip(REGIONS, (0.62, 0.49, 0.45, 0.36)))
MONTHLY = (0.92, 0.90, 0.98, 1.06, 1.01, 1.02, 1.13, 1.09, 1.05, 1.10, 1.22, 1.43)
WEEKEND = {"Online": 1.07, "Retail": 1.35}   # Saturday and Sunday
GIFT_MONTH, GIFT = 12, 1.6                   # December mugs
NOISE = (0.68, 1.32)                         # uniform multiplicative noise
ROUTINE_SHARE, ROUTINE_DISCOUNT = 0.25, "0.05"
# The late-November online promotion: 12.5% off, Monday 24 to Sunday 30 November,
# and 22% more units than the same lines would have sold without it.
PROMO_MONTH, PROMO_FIRST_DAY = 11, 24
PROMO_DISCOUNT, PROMO_LIFT = "0.125", 1.22


def in_promotion(current: date, channel: str) -> bool:
    return channel == "Online" and current.month == PROMO_MONTH and current.day >= PROMO_FIRST_DAY


def simulate(seed: int = SEED, promotion: bool = True):
    """One daily sales line for each combination of region, channel and product.

    With ``promotion=False`` the same lines are drawn as if the promotion had not run:
    the promotion lines get the routine discount process and no extra units, and every
    other line, and every random draw, is unchanged. The routine discounts for those
    lines come from a separate random stream, so that the main stream stays aligned.
    """
    rng = Random(seed)
    spare = Random(seed + 1)
    for day in range(365):
        current = date(2025, 1, 1) + timedelta(days=day)
        weekend = current.weekday() >= 5
        for region, channel, item in product(REGIONS, CHANNELS, PRODUCTS):
            online = channel == "Online"
            mix = ONLINE[region] if online else 1 - ONLINE[region]
            weekly = WEEKEND[channel] if weekend else 1
            gift = GIFT if item == "Mugs" and current.month == GIFT_MONTH else 1
            level = BASE_UNITS[item] * SCALE[region] * mix * MONTHLY[current.month - 1]
            window = in_promotion(current, channel)
            promo = window and promotion
            if promo:
                discount = PROMO_DISCOUNT
            else:
                draw = spare if window else rng
                discount = ROUTINE_DISCOUNT if draw.random() < ROUTINE_SHARE else "0.00"
            noise = NOISE[0] + (NOISE[1] - NOISE[0]) * rng.random()
            units = max(1, round(level * weekly * gift * noise * (PROMO_LIFT if promo else 1)))
            yield dict(
                date=current.isoformat(), region=region, channel=channel, product=item,
                units=str(units), unit_price=PRICES[item], discount_pct=discount,
            )
