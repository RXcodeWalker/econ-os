"""FRED series family catalog — vendor knowledge lives here, not in the planner."""

from __future__ import annotations

# Semantic family → FRED series IDs
FRED_FAMILY_CATALOG: dict[str, list[str]] = {
    "cpi": ["CPIAUCSL"],
    "core_cpi": ["CPILFESL"],
    "inflation": ["CPIAUCSL", "CPILFESL"],
    "fed_funds": ["FEDFUNDS"],
    "rates": ["FEDFUNDS", "DGS10", "DGS2"],
    "treasury_10y": ["DGS10"],
    "treasury_2y": ["DGS2"],
    "gdp": ["GDP", "GDPC1"],
    "unemployment": ["UNRATE"],
    "payrolls": ["PAYEMS"],
    "industrial_production": ["INDPRO"],
    "retail_sales": ["RSAFS"],
    "housing": ["HOUST", "CSUSHPISA"],
    "fx_usd": ["DTWEXBGS"],
    "oil": ["DCOILWTICO"],
    "money_supply": ["M2SL"],
}

DEFAULT_MACRO_FAMILIES = ["cpi", "fed_funds", "gdp", "unemployment"]


def series_for_families(families: list[str]) -> list[str]:
    series: list[str] = []
    for fam in families:
        key = fam.lower().strip().replace(" ", "_")
        series.extend(FRED_FAMILY_CATALOG.get(key, []))
    # de-dupe preserving order
    return list(dict.fromkeys(series))
