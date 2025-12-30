from __future__ import annotations

import re
from datetime import date, datetime, timezone

from dealscout.extract.patterns import (
    AMOUNT_REGEX,
    CO_LED_BY_REGEX,
    LED_BY_REGEX,
    PARTICIPATION_REGEX,
    ROUND_REGEX,
    split_investors,
)
from dealscout.models import DealEvent
from dealscout.utils.text import flatten_text


def _snippet(text: str, start: int, end: int, window: int = 50) -> str:
    left = max(0, start - window)
    right = min(len(text), end + window)
    return flatten_text(text[left:right])


def _parse_amount(text: str) -> tuple[str | None, str | None, str | None]:
    if "undisclosed" in text.lower():
        return "Undisclosed", None, "undisclosed"
    match = AMOUNT_REGEX.search(text)
    if not match:
        return None, None, None
    symbol, number, unit = match.groups()
    currency = {"$": "USD", "€": "EUR", "£": "GBP"}.get(symbol, "USD")
    value = number.replace(",", "")
    multiplier = 1
    if unit:
        unit_lower = unit.lower()
        if unit_lower in {"million", "m"}:
            multiplier = 1_000_000
        elif unit_lower in {"billion", "bn"}:
            multiplier = 1_000_000_000
        elif unit_lower == "k":
            multiplier = 1_000
    try:
        amount_num = float(value) * multiplier
        amount_str = str(int(amount_num))
    except ValueError:
        amount_str = value
    return amount_str, currency, _snippet(text, match.start(), match.end())


def _parse_round(text: str) -> tuple[str | None, str | None]:
    match = ROUND_REGEX.search(text)
    if not match:
        return None, None
    round_value = match.group(0).title().replace("Series ", "Series ")
    return round_value, _snippet(text, match.start(), match.end())


def _clean_company(value: str) -> str:
    return value.strip().rstrip(":–—- ").strip()


def _parse_company(title: str, text: str) -> str:
    patterns = [
        r"^(?P<company>.+?)\s+(raised|raises|secures|lands|closes|bags|announces)",
        r"^(?P<company>.+?)[:–—-]\s+",
    ]
    for pattern in patterns:
        match = re.match(pattern, title, re.IGNORECASE)
        if match:
            return _clean_company(match.group("company"))

    acquire_match = re.search(
        r"(?P<acquirer>.+?)\s+acquires\s+(?P<target>.+?)(?:\s+for\b|$)",
        title,
        re.IGNORECASE,
    )
    if acquire_match:
        return _clean_company(acquire_match.group("target"))

    anchor = re.search(r"\b(raised|raises|secured|secures|closed|closes|announced|announces)\b", text, re.IGNORECASE)
    if anchor:
        window_start = max(0, anchor.start() - 80)
        window = text[window_start:anchor.start()]
        proper = re.findall(r"\b([A-Z][A-Za-z0-9&.-]+(?:\s+[A-Z][A-Za-z0-9&.-]+){0,2})\b", window)
        if proper:
            return _clean_company(proper[-1])

    return _clean_company(title.split("-")[0])


def _parse_investors(text: str) -> tuple[list[str], list[str], list[str]]:
    lead = []
    other = []
    evidence = []
    match = LED_BY_REGEX.search(text)
    if match:
        lead_raw = match.group(1).strip()
        lead = split_investors(lead_raw)
        evidence.append(_snippet(text, match.start(), match.end()))
    match = CO_LED_BY_REGEX.search(text)
    if match:
        lead_raw = match.group(1).strip()
        lead.extend(split_investors(lead_raw))
        evidence.append(_snippet(text, match.start(), match.end()))
    match = PARTICIPATION_REGEX.search(text)
    if match:
        other_raw = match.group(2).strip()
        other = split_investors(other_raw)
        evidence.append(_snippet(text, match.start(), match.end()))
    return lead, other, evidence


def confidence_score(
    *,
    has_amount: bool,
    has_round: bool,
    has_lead: bool,
    corroborated: bool = False,
    contradictions: bool = False,
) -> float:
    score = 0.4
    if has_amount:
        score += 0.2
    if has_round:
        score += 0.2
    if has_lead:
        score += 0.1
    if corroborated:
        score += 0.1
    if contradictions:
        score -= 0.2
    return max(0.0, min(1.0, score))


def parse_event(
    *,
    title: str,
    text: str,
    event_type: str,
    source_url: str,
    published_at: datetime | None,
) -> DealEvent:
    company_name = _parse_company(title, text)
    amount, currency, amount_snippet = _parse_amount(text)
    round_type, round_snippet = _parse_round(text)
    lead_investors, other_investors, investor_snippets = _parse_investors(text)
    announced_date = (published_at or datetime.now(timezone.utc)).date()

    evidence = []
    if amount_snippet:
        evidence.append(amount_snippet)
    if round_snippet:
        evidence.append(round_snippet)
    evidence.extend(investor_snippets)

    score = confidence_score(
        has_amount=amount is not None and amount != "Undisclosed",
        has_round=round_type is not None,
        has_lead=bool(lead_investors),
    )

    return DealEvent(
        company_name=company_name,
        event_type=event_type,
        round_type=round_type,
        amount=amount,
        currency=currency,
        announced_date=announced_date,
        lead_investors=lead_investors,
        other_investors=other_investors,
        source_urls=[source_url],
        evidence_snippets=evidence,
        source_evidence=evidence,
        confidence_score=score,
    )
