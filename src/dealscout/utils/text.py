from __future__ import annotations

import hashlib

from dealscout.utils.url import canonicalize_url


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def flatten_text(value: str) -> str:
    return " ".join(value.split())
