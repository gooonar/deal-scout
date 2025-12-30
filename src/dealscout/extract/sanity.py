from __future__ import annotations

import re

from dealscout.config import SourceConfig
from dealscout.utils.text import flatten_text


TITLE_EXACT_DENY = {"about", "legal", "privacy", "terms", "disclaimer", "home"}
TITLE_PREFIX_DENY = re.compile(r"^(top\s+\d+|best\s+\d+|how to|guide|explained|opinion|analysis)\b", re.IGNORECASE)


def is_sane(title: str, text: str, source: SourceConfig) -> bool:
    min_chars = source.min_text_chars or 1200
    if len(text.strip()) < min_chars:
        return False

    title_norm = flatten_text(title).strip().lower()
    if title_norm in TITLE_EXACT_DENY:
        return False
    if TITLE_PREFIX_DENY.search(title_norm):
        return False
    if title_norm in {t.lower() for t in (source.deny_titles or [])}:
        return False

    return True
