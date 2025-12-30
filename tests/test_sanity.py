from __future__ import annotations

from pathlib import Path

from trafilatura import extract

from dealscout.config import SourceConfig
from dealscout.extract.sanity import is_sane


def test_sanity_rejects_legal_page() -> None:
    html = Path("tests/fixtures/html/legal.html").read_text()
    text = extract(html) or ""
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"])
    assert is_sane("Legal", text, source) is False


def test_sanity_rejects_short_page() -> None:
    html = Path("tests/fixtures/html/short.html").read_text()
    text = extract(html) or ""
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=1000)
    assert is_sane("Short", text, source) is False


def test_sanity_accepts_article() -> None:
    html = Path("tests/fixtures/html/article.html").read_text()
    text = extract(html) or ""
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=100)
    assert is_sane("Acme raises $10M Series A", text, source) is True


def test_sanity_rejects_listicle_title() -> None:
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=10)
    assert is_sane("Top 10 funding lessons", "Lots of text here.", source) is False
