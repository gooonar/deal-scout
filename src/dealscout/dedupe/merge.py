from __future__ import annotations

from dealscout.models import DealEvent


def _pick(preferred: DealEvent, other: DealEvent) -> DealEvent:
    return preferred if preferred.confidence_score >= other.confidence_score else other


def merge_events(left: DealEvent, right: DealEvent) -> DealEvent:
    primary = _pick(left, right)
    secondary = right if primary is left else left

    merged = DealEvent(
        event_id=primary.event_id,
        company_name=primary.company_name,
        company_website=primary.company_website or secondary.company_website,
        event_type=primary.event_type,
        round_type=primary.round_type or secondary.round_type,
        amount=primary.amount or secondary.amount,
        currency=primary.currency or secondary.currency,
        announced_date=primary.announced_date,
        lead_investors=sorted(set(primary.lead_investors + secondary.lead_investors)),
        other_investors=sorted(set(primary.other_investors + secondary.other_investors)),
        source_urls=sorted(set(primary.source_urls + secondary.source_urls)),
        evidence_snippets=sorted(set(primary.evidence_snippets + secondary.evidence_snippets)),
        source_evidence=sorted(set(primary.source_evidence + secondary.source_evidence)),
        confidence_score=max(primary.confidence_score, secondary.confidence_score),
    )
    return merged
