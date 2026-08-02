"""Deprecated — use acquisition runtime + interpreters."""

async def run_market_agent(plan):
    raise RuntimeError("run_market_agent removed; use app.acquisition.runtime.run_acquisition")
