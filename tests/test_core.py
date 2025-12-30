from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from trafilatura import extract

from dealscout.config import SourceConfig
from dealscout.dedupe.fingerprint import make_fingerprint
from dealscout.dedupe.merge import merge_events
from dealscout.extract.detect import detect_deal
from dealscout.extract.parse_event import parse_event
from dealscout.ingest.rss_ingestor import ingest_rss
from dealscout.output.csv_writer import write_deal_events
from dealscout.utils.text import canonicalize_url


def test_canonicalize_url_removes_tracking() -> None:
    url = "https://example.com/story?utm_source=rss&fbclid=123&keep=ok"
    cleaned = canonicalize_url(url)
    assert "utm_source" not in cleaned
    assert "fbclid" not in cleaned
    assert "keep=ok" in cleaned


def test_rss_ingestor_reads_fixture() -> None:
    fixture = Path("tests/fixtures/rss/sample.xml")
    source = SourceConfig(name="Sample", type="rss", urls=[fixture.as_posix()])
    articles, _, _, _ = ingest_rss(source, fixture.as_posix())
    assert articles
    assert articles[0].title.startswith("Acme raises")
    assert "utm_source" not in articles[0].url


def test_html_extraction_fixture() -> None:
    html = Path("tests/fixtures/html/sample.html").read_text()
    text = extract(html)
    assert text
    assert "Acme raised" in text


def test_detect_deal() -> None:
    assert detect_deal("Acme raises $25M", "")[0] is True
    assert detect_deal("Opinion: the market", "Thoughts")[0] is False
    assert detect_deal("How to raise a Series A", "Tips for founders")[0] is False


def test_parse_event() -> None:
    event = parse_event(
        title="Acme raises $25M Series A led by Sequoia",
        text="Acme raised $25M in a Series A led by Sequoia. Participation from Lightspeed.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.amount == "25000000"
    assert event.round_type == "Series A"
    assert "Sequoia" in event.lead_investors
    assert event.evidence_snippets


def test_merge_events_and_fingerprint() -> None:
    e1 = parse_event(
        title="Acme raises $25M Series A",
        text="Acme raised $25M in a Series A led by Sequoia.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    e2 = parse_event(
        title="Acme raises $25M Series A",
        text="Acme raised $25M in a Series A led by Lightspeed.",
        event_type="funding_round",
        source_url="https://example.com/b",
        published_at=datetime(2024, 12, 11, tzinfo=timezone.utc),
    )
    fp1 = make_fingerprint(
        company_name=e1.company_name,
        round_type=e1.round_type,
        amount=e1.amount,
        announced_date=e1.announced_date,
    )
    fp2 = make_fingerprint(
        company_name=e2.company_name,
        round_type=e2.round_type,
        amount=e2.amount,
        announced_date=e2.announced_date,
    )
    assert fp1 == fp2
    merged = merge_events(e1, e2)
    assert len(merged.source_urls) == 2


def test_csv_writer_determinism(tmp_path: Path) -> None:
    e1 = parse_event(
        title="Beta raises $5M Seed",
        text="Beta raised $5M seed led by Alpha.",
        event_type="funding_round",
        source_url="https://example.com/beta",
        published_at=datetime(2024, 12, 12, tzinfo=timezone.utc),
    )
    e2 = parse_event(
        title="Acme raises $25M Series A",
        text="Acme raised $25M in a Series A led by Sequoia.",
        event_type="funding_round",
        source_url="https://example.com/acme",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    path = tmp_path / "deal_events.csv"
    write_deal_events(path, [e2, e1])
    first = path.read_text()
    write_deal_events(path, [e2, e1])
    second = path.read_text()
    assert first == second
