from __future__ import annotations

from datetime import datetime, timezone

from dealscout.extract.parse_event import parse_event


def test_company_name_from_title_patterns() -> None:
    event = parse_event(
        title="Acme raises $10M Series A",
        text="Acme raised $10M in a Series A.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.company_name == "Acme"


def test_company_name_from_colon_title() -> None:
    event = parse_event(
        title="Acme: raises $10M Series A",
        text="Acme raised $10M in a Series A.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.company_name == "Acme"


def test_company_name_acquisition_target() -> None:
    event = parse_event(
        title="BigCo acquires SmallCo for $10M",
        text="BigCo acquired SmallCo.",
        event_type="acquisition",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.company_name == "SmallCo"


def test_amount_parsing_shorthand() -> None:
    event = parse_event(
        title="Acme raises $25M",
        text="Acme raised $25M.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.amount == "25000000"
    assert event.currency == "USD"


def test_amount_parsing_gbp_eur() -> None:
    event = parse_event(
        title="Acme raises",
        text="Acme raised £3.2m and later €10 million.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.amount == "3200000"
    assert event.currency == "GBP"


def test_undisclosed_amount() -> None:
    event = parse_event(
        title="Acme raises",
        text="Acme raised an undisclosed amount.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert event.amount == "Undisclosed"


def test_investor_parsing() -> None:
    event = parse_event(
        title="Acme raises",
        text="Acme raised a round led by Sequoia and a16z with participation from Index Ventures.",
        event_type="funding_round",
        source_url="https://example.com/a",
        published_at=datetime(2024, 12, 10, tzinfo=timezone.utc),
    )
    assert "Sequoia" in event.lead_investors
    assert "a16z" in event.lead_investors
    assert "Index Ventures" in event.other_investors
