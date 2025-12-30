from __future__ import annotations

import re

from dealscout.llm.schema import LLMDealDecision


JUNK_COMPANY = re.compile(r"^(exclusive|\\d+|[$€£].*)$", re.IGNORECASE)


def apply_guardrails(decision: LLMDealDecision) -> tuple[LLMDealDecision, list[str], bool]:
    reasons: list[str] = []
    if not decision.is_deal or not decision.event:
        return decision, reasons, False

    event = decision.event
    if JUNK_COMPANY.match(event.company_name.strip()):
        reasons.append("junk_company_name")
        return LLMDealDecision(is_deal=False, reason_if_false="junk_company_name", event=None), reasons, True

    evidence = " ".join(event.source_evidence or event.evidence_snippets or [])

    if event.amount and not re.search(r"[$€£]|\\d", evidence):
        event.amount = None
        event.currency = None
        reasons.append("amount_no_evidence")

    if event.round_type and not re.search(r"(seed|series)", evidence, re.IGNORECASE):
        event.round_type = None
        reasons.append("round_no_evidence")

    if event.lead_investors:
        filtered = []
        for investor in event.lead_investors:
            if investor and investor.lower() in evidence.lower():
                filtered.append(investor)
            else:
                reasons.append("lead_investor_no_evidence")
        event.lead_investors = filtered

    if event.other_investors:
        filtered = []
        for investor in event.other_investors:
            if investor and investor.lower() in evidence.lower():
                filtered.append(investor)
            else:
                reasons.append("other_investor_no_evidence")
        event.other_investors = filtered

    decision.event = event
    return decision, reasons, False
