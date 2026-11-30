# By submitting this assignment, I agree to the following:
#   "Aggies do not lie, cheat, or steal, or tolerate those who do."
#   "I have not given or received any unauthorized aid on this assignment."
#
# Names:        Viswanathan Manickam
#               Aiden Bryant
#               Haddon Spencer
#               Jack Naizer
# Section:      517
# Assignment:   Lab 13
# Date:         11/28/2026
#

#
# YOUR CODE HERE
#
"""CSV export: one row per year (plus the current month) with the main indicators, every profession,
every interest group, goods prices, laws in force and building levels."""
import csv
from .data import GOODS, LAW_TITLES


def slug(text):
    return text.lower().replace(" & ", "_").replace("&", "and").replace(" ", "_").replace("'", "")


def _r(x, n=3):
    return round(float(x), n)


def build_row(sim):
    """Flatten the current state of a Simulation into an ordered dict of CSV columns."""
    s = sim.snapshot()
    row = {
        "country": s["country"], "year": s["year"], "month": s["month"] + 1,
        "population_k": _r(s["pop"], 1), "gdp_per_capita_index": _r(s["gdp_pc"], 1), "real_gdp_per_year": _r(s["gdp"], 1),
        "wage": _r(s["wage"]), "unemployment": _r(s["unemployment"]), "food_supply": _r(s["food"]), "industry_share": _r(s["industry"]),
        "treasury": _r(s["treasury"], 1), "debt": _r(s["debt"], 1), "income_per_month": _r(s["revenue"], 1),
        "spending_per_month": _r(s["expenses"], 1), "tariffs_per_month": _r(s["tariffs"], 1),
        "trade_balance_per_month": _r(s["trade_balance"], 1), "interest_rate": _r(s["interest"]), "credit_rating": _r(s["credit"], 1),
        "stability": _r(s["stability"], 1), "loyalists": _r(s["loyalists"]), "radicals": _r(s["radicals"]),
        "influence_weighted_support": _r(s["support"]), "inflation": _r(s["inflation"]), "price_level": _r(s["price_level"]),
        "literacy": _r(s["literacy"]), "technology": _r(s["tech"]), "world_frontier": _r(s["frontier"]),
        "last_harvest": _r(s["harvest"]), "at_war": int(s["war"]),
    }
    for r in sim.strata_rows():
        k = slug(r["name"])
        row[f"{k}_people_k"] = _r(r["pop"], 1)
        row[f"{k}_sol"] = _r(r["sol"], 2)
        row[f"{k}_radicals"] = _r(r["radical"])
    for r in sim.group_rows():
        k = slug(r["name"].replace("The ", ""))
        row[f"ig_{k}_popularity"] = _r(r["pop"])
        row[f"ig_{k}_power"] = _r(r["power"])
    for g, gd in enumerate(GOODS):
        row[f"price_{slug(gd.name)}"] = _r(sim.market.price[g] * sim.money.price_level, 3)
    for li, title in enumerate(LAW_TITLES):
        row[f"law_{slug(title)}"] = sim.laws.option(li).name
    for b in sim.economy.buildings:
        row[f"levels_{slug(b.d.name)}"] = _r(b.level, 2)
    return row


def write_csv(sim, path):
    """Write every recorded year, plus the current month if it is not already the last row. Returns the row count."""
    rows = list(sim.records)
    cur = build_row(sim)
    if not rows or (rows[-1]["year"], rows[-1]["month"]) != (cur["year"], cur["month"]):
        rows.append(cur)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)
