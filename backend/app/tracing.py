"""AgentHog tracing helpers for the EconOS research pipeline."""

from __future__ import annotations

import json
from typing import Any

from app.config import settings


def init_agenthog() -> bool:
    """Initialize AgentHog tracing. No-ops if AGENTOS_API_KEY is unset."""
    if not settings.AGENTOS_API_KEY:
        return False

    try:
        import agenthog

        agenthog.init(
            api_key=settings.AGENTOS_API_KEY,
            endpoint=settings.AGENTOS_ENDPOINT,
            workspace_id=settings.AGENTOS_WORKSPACE_ID,
            agent_id="econos-research-pipeline",
        )
        agenthog.autoinstrument()
        return True
    except Exception:
        return False


def _truncate(value: Any, limit: int = 500) -> Any:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text[:limit] + ("..." if len(text) > limit else "")


async def trace_tool_call(
    name: str,
    *,
    input: Any = None,
    output: Any = None,
    status: str = "success",
) -> None:
    """Record a hand-written tool call on the active trace."""
    try:
        import agenthog
        from agenthog import AsyncClient

        client = agenthog.get_default_client()
        if client is None:
            return

        traced_output = _truncate(output) if output is not None else output

        if isinstance(client, AsyncClient):
            await client.log_tool_call(
                name,
                input=input,
                output=traced_output,
                status=status,
            )
        else:
            client.log_tool_call(
                name,
                input=input,
                output=traced_output,
                status=status,
            )
    except Exception:
        return
