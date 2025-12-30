from __future__ import annotations

from dealscout.config import SourceConfig
from dealscout.utils.url import canonicalize_url, url_allowed


def test_canonicalize_strips_tracking_and_slash() -> None:
    url = "https://x.com/a/?utm_source=y&fbclid=123&gclid=456"
    assert canonicalize_url(url) == "https://x.com/a"


def test_url_allowed_denies_path_even_if_domain_allowed() -> None:
    source = SourceConfig(
        name="Example",
        type="html",
        urls=["https://example.com"],
        allow_domains=["example.com"],
        deny_regex=["^/guides"],
    )
    assert url_allowed("https://example.com/guides/how-to", source) is False
