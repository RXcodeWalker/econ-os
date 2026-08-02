"""Session memory hooks — no-op when MEMORY_ENABLED is false."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.config import settings


class MemoryStore:
    """In-process memory stub. Feature-flagged; off ⇒ identical behavior to no memory."""

    def __init__(self) -> None:
        self._sessions: Dict[str, List[Dict[str, Any]]] = {}

    @property
    def enabled(self) -> bool:
        return bool(getattr(settings, "MEMORY_ENABLED", False))

    def load_context(self, session_id: str, query: str) -> Optional[str]:
        if not self.enabled:
            return None
        prior = self._sessions.get(session_id) or []
        if not prior:
            return None
        return f"Prior notes ({len(prior)}): " + "; ".join(p.get("summary", "") for p in prior[-3:])

    def save_summary(self, session_id: str, summary: str, meta: Dict[str, Any] | None = None) -> None:
        if not self.enabled:
            return
        self._sessions.setdefault(session_id, []).append({"summary": summary, **(meta or {})})


memory_store = MemoryStore()
