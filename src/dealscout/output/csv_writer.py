from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Iterable

from dealscout.models import CompanyProfile, DealEvent, RecruiterBrief
from dealscout.utils.text import flatten_text


def _serialize_list(values: list[str]) -> str:
    return ";".join([_sanitize(v) for v in values])


def _sanitize(value: str | None) -> str:
    if value is None:
        return ""
    return flatten_text(value)


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_deal_events(path: Path, events: list[DealEvent]) -> None:
    _ensure_dir(path.parent)
    rows = sorted(
        events,
        key=lambda e: (-e.announced_date.toordinal(), e.company_name.lower()),
    )
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "event_id",
                "company_name",
                "company_website",
                "event_type",
                "round_type",
                "amount",
                "currency",
                "announced_date",
                "lead_investors",
                "other_investors",
                "source_urls",
                "confidence_score",
            ]
        )
        for event in rows:
            writer.writerow(
                [
                    event.event_id,
                    _sanitize(event.company_name),
                    _sanitize(event.company_website),
                    event.event_type,
                    _sanitize(event.round_type),
                    _sanitize(event.amount),
                    _sanitize(event.currency),
                    event.announced_date.isoformat(),
                    _serialize_list(event.lead_investors),
                    _serialize_list(event.other_investors),
                    _serialize_list(event.source_urls),
                    f"{event.confidence_score:.2f}",
                ]
            )


def write_company_profiles(path: Path, profiles: list[CompanyProfile]) -> None:
    _ensure_dir(path.parent)
    rows = sorted(profiles, key=lambda p: p.company_name.lower())
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "company_name",
                "website",
                "hq_country",
                "employee_size_band",
                "company_type",
                "customer_type",
                "gtm_motion",
                "product_summary",
            ]
        )
        for profile in rows:
            writer.writerow(
                [
                    _sanitize(profile.company_name),
                    _sanitize(profile.website),
                    _sanitize(profile.hq_country),
                    _sanitize(profile.employee_size_band),
                    _sanitize(profile.company_type),
                    _sanitize(profile.customer_type),
                    _sanitize(profile.gtm_motion),
                    _sanitize(profile.product_summary),
                ]
            )


def write_recruiter_briefs(path: Path, briefs: list[RecruiterBrief]) -> None:
    _ensure_dir(path.parent)
    rows = sorted(briefs, key=lambda b: b.company_name.lower())
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "company_name",
                "event_summary",
                "why_it_matters",
                "likely_roles_next_90_days",
                "recommended_next_actions",
                "confidence_score",
            ]
        )
        for brief in rows:
            writer.writerow(
                [
                    _sanitize(brief.company_name),
                    _sanitize(brief.event_summary),
                    _serialize_list([_sanitize(x) for x in brief.why_it_matters]),
                    _serialize_list([_sanitize(x) for x in brief.likely_roles_next_90_days]),
                    _serialize_list([_sanitize(x) for x in brief.recommended_next_actions]),
                    f"{brief.confidence_score:.2f}",
                ]
            )


def write_rejections(path: Path, rows: list[dict[str, str]]) -> None:
    _ensure_dir(path.parent)
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "url", "title", "reason", "stage"])
        for row in rows:
            writer.writerow(
                [
                    _sanitize(row.get("source", "")),
                    _sanitize(row.get("url", "")),
                    _sanitize(row.get("title", "")),
                    _sanitize(row.get("reason", "")),
                    _sanitize(row.get("stage", "")),
                ]
            )
