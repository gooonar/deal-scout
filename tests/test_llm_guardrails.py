from __future__ import annotations

from datetime import date

from dealscout.llm.guardrails import apply_guardrails
from dealscout.llm.schema import LLMDealDecision
from dealscout.models import DealEvent


def test_guardrails_rejects_junk_company_name() -> None:
    event = DealEvent(
        company_name="£2B+",
        event_type="funding_round",
        announced_date=date(2024, 1, 1),
        source_urls=["https://example.com"],
        evidence_snippets=["£2B+ round"],
        source_evidence=["£2B+ round"],
        confidence_score=0.5,
    )
    decision = LLMDealDecision(is_deal=True, event=event)
    new_decision, reasons, rejected = apply_guardrails(decision)
    assert rejected is True
    assert new_decision.is_deal is False
    assert "junk_company_name" in reasons


def test_guardrails_nulls_amount_without_evidence() -> None:
    event = DealEvent(
        company_name="Acme",
        event_type="funding_round",
        amount="1000000",
        currency="USD",
        announced_date=date(2024, 1, 1),
        source_urls=["https://example.com"],
        evidence_snippets=["Acme announced a round."],
        source_evidence=["Acme announced a round."],
        confidence_score=0.5,
    )
    decision = LLMDealDecision(is_deal=True, event=event)
    new_decision, reasons, rejected = apply_guardrails(decision)
    assert rejected is False
    assert new_decision.event is not None
    assert new_decision.event.amount is None
    assert "amount_no_evidence" in reasons
