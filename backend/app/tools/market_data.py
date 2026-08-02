"""Market data tools — RawObservation only."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import List

import yfinance as yf
from duckduckgo_search import DDGS

from app.orchestrator.state import Lane, Provenance, RawObservation, new_id
from app.tools.reliability import prior_for_source, prior_for_url
from app.tracing import trace_tool_call

logger = logging.getLogger(__name__)


async def ticker_fundamentals(tickers: List[str], *, lane: Lane = "MARKETS") -> List[RawObservation]:
    results: List[RawObservation] = []
    now = datetime.now(timezone.utc).isoformat()
    loop = asyncio.get_event_loop()

    for ticker in tickers:
        try:
            def get_ticker_data():
                t = yf.Ticker(ticker)
                info = t.info
                hist = t.history(period="1mo")
                return info, hist

            info, hist = await loop.run_in_executor(None, get_ticker_data)
            chart_data = []
            if hist is not None and not hist.empty:
                for date, row in hist.iterrows():
                    chart_data.append({"date": date.strftime("%Y-%m-%d"), "value": float(row["Close"])})

            text = (
                f"Ticker: {ticker}\n"
                f"Name: {info.get('longName', 'N/A')}\n"
                f"Sector: {info.get('sector', 'N/A')}\n"
                f"Industry: {info.get('industry', 'N/A')}\n"
                f"Market Cap: {info.get('marketCap', 'N/A')}\n"
                f"Forward P/E: {info.get('forwardPE', 'N/A')}\n"
                f"Current Price: {info.get('currentPrice', 'N/A')}\n"
            )
            source = "Yahoo Finance"
            results.append(
                RawObservation(
                    id=new_id("obs"),
                    modality="fundamentals",
                    lane=lane,
                    title=f"{ticker} Fundamentals & Price",
                    content={"type": "chart", "series_id": ticker, "data": chart_data, "text": text},
                    provenance=Provenance(
                        tool_name="ticker_fundamentals",
                        request={"ticker": ticker},
                        retrieved_at=now,
                        source_org=source,
                        url=f"https://finance.yahoo.com/quote/{ticker}",
                    ),
                    source_reliability_prior=prior_for_source(source),
                )
            )
        except Exception as e:
            logger.warning("Failed ticker_fundamentals for %s: %s", ticker, e)
            results.append(
                RawObservation(
                    id=new_id("obs"),
                    modality="failed",
                    lane=lane,
                    title=f"Failed fundamentals: {ticker}",
                    content={"error": str(e), "ticker": ticker},
                    provenance=Provenance(
                        tool_name="ticker_fundamentals",
                        request={"ticker": ticker},
                        retrieved_at=now,
                        source_org="Yahoo Finance",
                    ),
                    source_reliability_prior=0.0,
                    failed=True,
                )
            )

    await trace_tool_call(
        "ticker_fundamentals",
        input={"tickers": tickers},
        output={"observation_count": len(results)},
    )
    return results


async def ticker_news(tickers: List[str], *, lane: Lane = "MARKETS", limit: int = 3) -> List[RawObservation]:
    results: List[RawObservation] = []
    now = datetime.now(timezone.utc).isoformat()
    loop = asyncio.get_event_loop()

    for ticker in tickers:
        try:
            def get_news():
                return yf.Ticker(ticker).news or []

            news = await loop.run_in_executor(None, get_news)
            for n in news[:limit]:
                publisher = n.get("publisher", "Yahoo Finance")
                link = n.get("link", "")
                results.append(
                    RawObservation(
                        id=new_id("obs"),
                        modality="news",
                        lane=lane,
                        title=n.get("title", f"{ticker} news"),
                        content=n.get("title", ""),
                        provenance=Provenance(
                            tool_name="ticker_news",
                            request={"ticker": ticker},
                            retrieved_at=now,
                            source_org=publisher,
                            url=link,
                        ),
                        source_reliability_prior=prior_for_url(link, prior_for_source("Yahoo Finance")),
                    )
                )
        except Exception as e:
            logger.warning("Failed ticker_news for %s: %s", ticker, e)

    await trace_tool_call(
        "ticker_news",
        input={"tickers": tickers},
        output={"observation_count": len(results)},
    )
    return results


async def web_search(queries: List[str], *, lane: Lane = "MARKETS", max_results: int = 3) -> List[RawObservation]:
    results: List[RawObservation] = []
    now = datetime.now(timezone.utc).isoformat()
    loop = asyncio.get_event_loop()

    for query in queries:
        try:
            def get_ddg_data():
                with DDGS() as ddgs:
                    return list(ddgs.text(query, max_results=max_results))

            search_results = await loop.run_in_executor(None, get_ddg_data)
            for res in search_results:
                href = res.get("href", "")
                results.append(
                    RawObservation(
                        id=new_id("obs"),
                        modality="search_snippet",
                        lane=lane,
                        title=res.get("title", "Search Result"),
                        content=res.get("body", ""),
                        provenance=Provenance(
                            tool_name="web_search",
                            request={"query": query},
                            retrieved_at=now,
                            source_org="DuckDuckGo Search",
                            url=href,
                        ),
                        source_reliability_prior=prior_for_url(href),
                    )
                )
        except Exception as e:
            logger.warning("Failed web_search for %s: %s", query, e)

    await trace_tool_call(
        "web_search",
        input={"queries": queries},
        output={"observation_count": len(results)},
    )
    return results


# Legacy combined entrypoint
async def fetch_market_data(queries: List[str], tickers: List[str] | None = None):
    tickers = tickers or []
    obs = []
    if tickers:
        obs.extend(await ticker_fundamentals(tickers))
        obs.extend(await ticker_news(tickers))
    if queries:
        obs.extend(await web_search(queries))
    return obs
