from __future__ import annotations

from dealscout.models import DealEvent, RecruiterBrief
from dealscout.extract.classify_gtm import classify_hiring


ROLE_MAP = {
    "High": ["Head of Sales", "VP Sales", "Growth Marketing", "RevOps"],
    "Medium": ["Sales Lead", "Growth Marketing", "Customer Success"],
    "Low": ["Founding Sales", "Marketing Generalist"],
}


def build_recruiter_brief(event: DealEvent) -> RecruiterBrief:
    hiring = classify_hiring(event.round_type)
    amount_part = f" {event.amount} {event.currency}" if event.amount and event.currency else ""
    round_part = f" {event.round_type}" if event.round_type else ""
    event_summary = f"{event.company_name} announced{round_part}{amount_part} funding.".strip()

    why_it_matters = [
        f"Hiring likelihood: {hiring}",
        "Fresh capital typically accelerates GTM hiring",
    ]
    roles = ROLE_MAP.get(hiring, ROLE_MAP["Low"])
    recommended = [
        "Validate GTM leadership gaps",
        "Identify recent leadership hires",
        "Track new GTM job postings",
    ]

    return RecruiterBrief(
        company_name=event.company_name,
        event_summary=event_summary,
        why_it_matters=why_it_matters,
        likely_roles_next_90_days=roles,
        recommended_next_actions=recommended,
        confidence_score=event.confidence_score,
    )
