from __future__ import annotations

import re


KEYWORDS = ["builds", "provides", "offers", "platform", "software", "helps"]


def extract_product_summary(text: str) -> str | None:
    sentences = re.split(r"(?<=[.!?])\\s+", text.strip())
    for sentence in sentences:
        lowered = sentence.lower()
        if any(keyword in lowered for keyword in KEYWORDS):
            return sentence.strip()
    return None
