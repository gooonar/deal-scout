from __future__ import annotations

from pathlib import Path

from dealscout.config import SourceConfig
from dealscout.extract.sanity import is_sane


def test_listicle_rejected_by_sanity() -> None:
    text = Path("tests/fixtures/text/listicle.txt").read_text()
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=10)
    assert is_sane("Top 10 AI tools", text, source) is False


def test_advice_rejected_by_sanity() -> None:
    text = Path("tests/fixtures/text/advice_article.txt").read_text()
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=10)
    assert is_sane("How to raise a Series A", text, source) is False


def test_real_funding_passes_sanity() -> None:
    text = Path("tests/fixtures/text/real_funding_article.txt").read_text()
    source = SourceConfig(name="Example", type="html", urls=["https://example.com"], min_text_chars=10)
    assert is_sane("Acme raises $10M Series A", text, source) is True
