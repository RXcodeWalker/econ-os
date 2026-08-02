"""SemanticEvidenceRequest → concrete tool calls."""

from __future__ import annotations

import re
from typing import List

from app.acquisition.catalog import DEFAULT_MACRO_FAMILIES, series_for_families
from app.orchestrator.state import SemanticEvidenceRequest

_TICKER_RE = re.compile(r"\b[A-Z]{1,5}\b")


def normalize_tickers(entities: list[str]) -> list[str]:
    out: list[str] = []
    for e in entities:
        e = e.strip().upper()
        if not e:
            continue
        # common name map
        aliases = {
            "NVIDIA": "NVDA",
            "AMD": "AMD",
            "APPLE": "AAPL",
            "MICROSOFT": "MSFT",
            "TESLA": "TSLA",
            "GOOGLE": "GOOGL",
            "ALPHABET": "GOOGL",
        }
        out.append(aliases.get(e, e if _TICKER_RE.fullmatch(e) else e))
    return list(dict.fromkeys(out))


def build_search_queries(req: SemanticEvidenceRequest) -> list[str]:
    queries = []
    if req.need:
        queries.append(req.need)
    for t in req.topics:
        queries.append(f"{t} {req.geography}".strip())
    if req.lane == "POLICY" and req.need:
        queries.append(f"{req.need} economic policy impact")
    if req.lane == "COMPANY" and req.entities:
        queries.append(f"{' vs '.join(req.entities)} industry competitive outlook")
    return list(dict.fromkeys(q for q in queries if q))[:5]


class ToolCallPlan(dict):
    """Simple structured plan of tool invocations."""


def adapt_request(req: SemanticEvidenceRequest) -> List[dict]:
    """Return list of {tool, kwargs} for the acquisition runtime."""
    calls: List[dict] = []
    lane = req.lane

    if lane == "MACRO":
        families = req.families or DEFAULT_MACRO_FAMILIES
        series = series_for_families(families)
        if not series:
            series = series_for_families(DEFAULT_MACRO_FAMILIES)
        # one call per family group for provenance clarity
        for fam in families or DEFAULT_MACRO_FAMILIES:
            fam_series = series_for_families([fam])
            if fam_series:
                calls.append(
                    {
                        "tool": "fred_observations",
                        "kwargs": {"series_ids": fam_series, "lane": lane, "family": fam},
                    }
                )
        if not calls and series:
            calls.append(
                {"tool": "fred_observations", "kwargs": {"series_ids": series, "lane": lane}}
            )
        # optional search for narrative context
        queries = build_search_queries(req)
        if queries:
            calls.append({"tool": "web_search", "kwargs": {"queries": queries[:2], "lane": lane}})

    elif lane == "MARKETS":
        tickers = normalize_tickers(req.entities)
        if tickers:
            calls.append({"tool": "ticker_fundamentals", "kwargs": {"tickers": tickers, "lane": lane}})
            calls.append({"tool": "ticker_news", "kwargs": {"tickers": tickers, "lane": lane}})
        queries = build_search_queries(req)
        if queries:
            calls.append({"tool": "web_search", "kwargs": {"queries": queries, "lane": lane}})

    elif lane == "POLICY":
        queries = build_search_queries(req) or [req.need or "US economic policy"]
        calls.append({"tool": "web_search", "kwargs": {"queries": queries, "lane": lane}})
        # macro backdrop often useful
        calls.append(
            {
                "tool": "fred_observations",
                "kwargs": {
                    "series_ids": series_for_families(["gdp", "fed_funds"]),
                    "lane": "MACRO",
                    "family": "policy_backdrop",
                },
            }
        )

    elif lane == "COMPANY":
        tickers = normalize_tickers(req.entities)
        if tickers:
            calls.append({"tool": "ticker_fundamentals", "kwargs": {"tickers": tickers, "lane": lane}})
            calls.append({"tool": "ticker_news", "kwargs": {"tickers": tickers, "lane": lane}})
        queries = build_search_queries(req)
        if queries:
            calls.append({"tool": "web_search", "kwargs": {"queries": queries, "lane": lane}})

    return calls
