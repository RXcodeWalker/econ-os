"""AgentHog tracing helpers — spans + typed events; no new framework."""

from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Iterator

from app.config import settings


def init_agenthog() -> bool:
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


def _truncate(value: Any, limit: int = 800) -> Any:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text[:limit] + ("..." if len(text) > limit else "")


def _client():
    try:
        import agenthog

        return agenthog.get_default_client()
    except Exception:
        return None


@contextmanager
def traced_run(session_id: str) -> Iterator[None]:
    try:
        import agenthog

        cm = agenthog.start_task_run(session_id=session_id, task_run_id=session_id)
    except Exception:
        cm = None
    if cm is None:
        yield
        return
    with cm:
        yield


@contextmanager
def stage_span(name: str) -> Iterator[None]:
    try:
        import agenthog

        cm = agenthog.start_span(name=name, kind="internal")
    except Exception:
        cm = None
    if cm is None:
        yield
        return
    with cm:
        yield


async def trace_tool_call(
    name: str,
    *,
    input: Any = None,
    output: Any = None,
    status: str = "success",
) -> None:
    try:
        from agenthog import AsyncClient

        client = _client()
        if client is None:
            return
        traced_output = _truncate(output) if output is not None else output
        if isinstance(client, AsyncClient):
            await client.log_tool_call(name, input=input, output=traced_output, status=status)
        else:
            client.log_tool_call(name, input=input, output=traced_output, status=status)
    except Exception:
        return


def log_business_event(name: str, **payload: Any) -> None:
    try:
        client = _client()
        if client is None:
            return
        # Prefer structured payload via truncated JSON in a known field set
        data = {k: _truncate(v, 400) for k, v in payload.items()}
        if hasattr(client, "log_business_event"):
            client.log_business_event(name=name, **{k: v for k, v in data.items() if k in ("revenue",)})
            # Also emit generic if supported
            try:
                client.log_business_event(name=name)
            except TypeError:
                pass
        # Fallback: encode artifact into tool_call-like side channel via emit if present
        if hasattr(client, "emit"):
            try:
                client.emit({"type": "business_event", "name": name, "payload": data})
            except Exception:
                pass
    except Exception:
        return


def log_artifact(artifact_type: str, payload: Any) -> None:
    log_business_event(f"artifact.{artifact_type}", summary=_truncate(payload, 600))


def log_handoff(from_stage: str, to_stage: str, summary: str = "") -> None:
    try:
        client = _client()
        if client is None:
            return
        if hasattr(client, "log_handoff"):
            try:
                client.log_handoff(from_agent=from_stage, to_agent=to_stage, summary=summary)
                return
            except TypeError:
                try:
                    client.log_handoff(from_stage, to_stage)
                    return
                except Exception:
                    pass
        log_business_event("handoff", frm=from_stage, to=to_stage, summary=summary)
    except Exception:
        return


def log_eval(name: str, score: float) -> None:
    try:
        client = _client()
        if client is None:
            return
        if hasattr(client, "log_eval"):
            client.log_eval(name=name, score=score)
    except Exception:
        return
