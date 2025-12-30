from __future__ import annotations

from dealscout.models import DealEvent


def compute_confidence(event: DealEvent, *, corroborated: bool = False, contradictions: bool = False) -> float:
    score = 0.5
    evidence_text = " ".join(event.source_evidence or event.evidence_snippets or [])
    if event.amount and evidence_text:
        score += 0.15
    if event.round_type and evidence_text:
        score += 0.15
    if event.lead_investors and evidence_text:
        score += 0.10
    if corroborated:
        score += 0.10
    if contradictions:
        score -= 0.20
    score = max(0.0, min(1.0, score))
    if not event.amount or not event.round_type:
        score = min(score, 0.6)
    return score
