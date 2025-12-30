from __future__ import annotations

from datetime import date

from dealscout.dedupe.normalize import normalize_company_name


def iso_week(value: date) -> str:
    year, week, _ = value.isocalendar()
    return f"{year}-W{week:02d}"


def make_fingerprint(
    *,
    company_name: str,
    round_type: str | None,
    amount: str | None,
    announced_date: date,
) -> str:
    company_norm = normalize_company_name(company_name)
    round_norm = (round_type or "unknown").lower()
    amount_norm = amount or "unknown"
    return "|".join([company_norm, round_norm, amount_norm, iso_week(announced_date)])
