"""Source reliability priors — static table only (tools never invent analytical confidence)."""

SOURCE_RELIABILITY_PRIOR = {
    "FRED": 1.0,
    "FRED (Mock)": 0.5,
    "Yahoo Finance": 0.95,
    "DuckDuckGo Search": 0.55,
    "calc_transform": 0.9,
    "unknown": 0.4,
}

DOMAIN_PRIOR_BOOST = {
    ".gov": 0.85,
    ".edu": 0.8,
    "bloomberg.com": 0.85,
    "reuters.com": 0.85,
    "wsj.com": 0.85,
    "ft.com": 0.85,
    "federalreserve.gov": 0.95,
    "bls.gov": 0.95,
}


def prior_for_source(source_org: str) -> float:
    return SOURCE_RELIABILITY_PRIOR.get(source_org, SOURCE_RELIABILITY_PRIOR["unknown"])


def prior_for_url(url: str, default: float = 0.55) -> float:
    href = (url or "").lower()
    for domain, score in DOMAIN_PRIOR_BOOST.items():
        if domain in href:
            return score
    return default
