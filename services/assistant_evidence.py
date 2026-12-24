"""Read-only service facade for M07-A evidence assembly."""
from __future__ import annotations
from typing import Any, Mapping
from models.assistant_evidence import (AssistantEvidence, EvidenceError, build_evidence,
                                       deterministic_summary, serialize_context)

def assemble_assistant_evidence(*, farm: Mapping[str, Any], knowledge: Mapping[str, Any],
                                climate: Mapping[str, Any] | None, rotation: Mapping[str, Any] | None,
                                economics: Mapping[str, Any] | None, **options: Any) -> AssistantEvidence:
    """Build a validated assistant contract without generating a model response."""
    return build_evidence(farm=farm, knowledge=knowledge, climate=climate,
                          rotation=rotation, economics=economics, **options)

__all__ = ["EvidenceError", "assemble_assistant_evidence", "serialize_context", "deterministic_summary"]
