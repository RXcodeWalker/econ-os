import logging
import asyncio
from typing import List
import yfinance as yf
from duckduckgo_search import DDGS
from app.orchestrator.state import Evidence
from app.tracing import trace_tool_call

logger = logging.getLogger(__name__)

async def fetch_market_data(queries: List[str], tickers: List[str] = None) -> List[Evidence]:
    if tickers is None:
        tickers = []
        
    results = []
    
    # 1. Fetch Ticker Data (Fundamentals + History)
    for ticker in tickers:
        try:
            # yfinance operations are blocking, run in executor
            loop = asyncio.get_event_loop()
            
            def get_ticker_data():
                t = yf.Ticker(ticker)
                info = t.info
                hist = t.history(period="1mo")
                # also get news
                news = t.news
                return info, hist, news
                
            info, hist, news = await loop.run_in_executor(None, get_ticker_data)
            
            # Prepare chart data
            chart_data = []
            if not hist.empty:
                for date, row in hist.iterrows():
                    chart_data.append({
                        "date": date.strftime("%Y-%m-%d"),
                        "value": float(row['Close'])
                    })
            
            extracted_text = (
                f"Ticker: {ticker}\n"
                f"Name: {info.get('longName', 'N/A')}\n"
                f"Sector: {info.get('sector', 'N/A')}\n"
                f"Market Cap: {info.get('marketCap', 'N/A')}\n"
                f"Forward P/E: {info.get('forwardPE', 'N/A')}\n"
                f"Current Price: {info.get('currentPrice', 'N/A')}\n"
            )
            
            results.append(Evidence(
                source="Yahoo Finance",
                title=f"{ticker} Fundamentals & Price",
                url=f"https://finance.yahoo.com/quote/{ticker}",
                extracted_text=extracted_text,
                confidence_score=1.0,
                relevance_explanation="Direct financial data from market source.",
                raw_data={"type": "chart", "series_id": ticker, "data": chart_data}
            ))
            
            # Add news from yfinance
            for n in news[:3]:
                results.append(Evidence(
                    source=n.get('publisher', 'Yahoo Finance'),
                    title=n.get('title', 'Market News'),
                    url=n.get('link', ''),
                    extracted_text=n.get('title', ''),
                    confidence_score=0.9,
                    relevance_explanation=f"Recent news article for {ticker}."
                ))
                
        except Exception as e:
            logger.warning(f"Failed to fetch yfinance data for {ticker}: {e}")
    
    # 2. Fetch Web Search Data
    for query in queries:
        try:
            loop = asyncio.get_event_loop()
            
            def get_ddg_data():
                with DDGS() as ddgs:
                    return list(ddgs.text(query, max_results=3))
                    
            search_results = await loop.run_in_executor(None, get_ddg_data)
            
            for res in search_results:
                # Basic domain scoring
                href = res.get('href', '').lower()
                score = 0.6 # default
                if '.gov' in href or '.edu' in href or 'bloomberg.com' in href or 'reuters.com' in href:
                    score = 0.85
                elif 'wsj.com' in href or 'ft.com' in href:
                    score = 0.85
                    
                results.append(Evidence(
                    source="DuckDuckGo Search",
                    title=res.get('title', 'Search Result'),
                    url=res.get('href', ''),
                    extracted_text=res.get('body', ''),
                    confidence_score=score,
                    relevance_explanation=f"Web search result for query: {query}"
                ))
        except Exception as e:
            logger.warning(f"Failed to fetch DDG data for {query}: {e}")

    await trace_tool_call(
        "fetch_market_data",
        input={"queries": queries, "tickers": tickers},
        output={"evidence_count": len(results), "sources": [e.source for e in results]},
    )
    return results
