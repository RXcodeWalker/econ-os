"""Deprecated — use acquisition runtime + interpreters."""

async def run_economic_agent(plan):
    raise RuntimeError("run_economic_agent removed; use app.acquisition.runtime.run_acquisition")
