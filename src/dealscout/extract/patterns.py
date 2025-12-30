from __future__ import annotations

import re


AMOUNT_REGEX = re.compile(r"([\$€£])\s?([\d,.]+)\s?(k|m|bn|million|billion)?", re.IGNORECASE)
ROUND_REGEX = re.compile(r"\b(seed|pre-seed|series\s+[a-z])\b", re.IGNORECASE)

LED_BY_REGEX = re.compile(
    r"led by ([^.;]+?)(?:\s+with participation from|\s+joined by|\s+including|\s+alongside|[.;]|$)",
    re.IGNORECASE,
)
CO_LED_BY_REGEX = re.compile(
    r"co-led by ([^.;]+?)(?:\s+with participation from|\s+joined by|\s+including|\s+alongside|[.;]|$)",
    re.IGNORECASE,
)
PARTICIPATION_REGEX = re.compile(r"(participation from|joined by|with participation from) ([^.;]+)", re.IGNORECASE)


def split_investors(raw: str) -> list[str]:
    cleaned = re.sub(r"\b(alongside|including)\b.*", "", raw, flags=re.IGNORECASE)
    parts = re.split(r",|\band\b|&", cleaned, flags=re.IGNORECASE)
    return [part.strip() for part in parts if part.strip()]
