from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from dealscout.config import SourceConfig


TRACKING_PREFIXES = ("utm_",)
TRACKING_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
DEFAULT_DENY_REGEX = [
    r"/tag/",
    r"/category/",
    r"/author/",
    r"/sitemap",
    r"/terms",
    r"/privacy",
    r"/about",
    r"/newsletter",
    r"/subscribe",
    r"/contact",
    r"/login",
    r"/signup",
    r"/guides",
    r"/show/",
    r"/press",
    r"/events",
]


def canonicalize_url(url: str) -> str:
    parts = urlparse(url)
    query_pairs = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key in TRACKING_KEYS or key.startswith(TRACKING_PREFIXES):
            continue
        query_pairs.append((key, value))
    new_query = urlencode(query_pairs)
    path = parts.path
    if path.endswith("/") and len(path) > 1:
        path = path.rstrip("/")
    cleaned = parts._replace(query=new_query, fragment="", path=path)
    return urlunparse(cleaned)


def url_allowed(url: str, source: SourceConfig) -> bool:
    parsed = urlparse(url)
    domain = parsed.netloc
    if source.allow_domains and domain not in source.allow_domains:
        return False

    path = parsed.path or "/"
    for pattern in DEFAULT_DENY_REGEX + (source.deny_regex or []):
        if re.search(pattern, path):
            return False
    if source.allow_regex and not any(re.search(pattern, path) for pattern in source.allow_regex):
        return False
    return True
