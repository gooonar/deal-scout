from __future__ import annotations

import re


DEAL_ANCHORS = [
    "raised",
    "raises",
    "secured",
    "secures",
    "closed",
    "closes",
    "funding",
    "financing",
    "round",
    "led by",
    "backed by",
    "acquired",
    "acquisition",
    "merger",
    "bought",
    "purchase",
]

COMPANY_SIGNAL = re.compile(
    r"\b([A-Z][A-Za-z0-9&.-]+(?:\s+[A-Z][A-Za-z0-9&.-]+){0,2})\s+"
    r"(raised|raises|secured|secures|closed|closes|announced|announces|acquired)\b"
)

AMOUNT_SIGNAL = re.compile(r"[$€£]\s?[\d,.]+|undisclosed", re.IGNORECASE)

DENYLIST = [
    "how to",
    "tips",
    "guide",
    "what to know",
    "remember while raising",
    "investors share",
    "opinion",
    "podcast",
    "interview",
]


def detect_deal(title: str, text: str) -> tuple[bool, str | None]:
    haystack = f"{title} {text}"
    lowered = haystack.lower()

    if not any(term in lowered for term in DEAL_ANCHORS):
        return False, None

    has_company = COMPANY_SIGNAL.search(haystack) is not None
    has_amount = AMOUNT_SIGNAL.search(haystack) is not None
    has_round = "series" in lowered or "seed" in lowered or "round" in lowered
    has_signal = has_company or (has_amount and has_round)

    if any(term in lowered for term in DENYLIST) and not has_signal:
        return False, None

    if any(term in lowered for term in ["acquired", "acquisition", "merger", "bought", "purchase"]):
        return True, "acquisition"
    return True, "funding_round"
