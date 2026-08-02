"""Helpers to present observations to LLM interpreters."""

from __future__ import annotations

from app.orchestrator.state import RawObservation


def observation_text(obs: RawObservation) -> str:
    if isinstance(obs.content, dict):
        if "text" in obs.content:
            return str(obs.content["text"])
        return str(obs.content)
    return str(obs.content)


def format_observations_for_prompt(observations: list[RawObservation]) -> str:
    blocks = []
    for obs in observations:
        blocks.append(
            f"- id={obs.id} lane={obs.lane} modality={obs.modality} "
            f"prior={obs.source_reliability_prior} failed={obs.failed}\n"
            f"  title: {obs.title}\n"
            f"  source: {obs.provenance.source_org} url={obs.provenance.url}\n"
            f"  content: {observation_text(obs)[:1200]}"
        )
    return "\n".join(blocks) if blocks else "(no observations)"
