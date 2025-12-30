from __future__ import annotations

import csv
import random
from collections import Counter
from pathlib import Path


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open() as f:
        reader = csv.DictReader(f)
        return list(reader)


def generate_report(input_dir: str | Path) -> str:
    input_dir = Path(input_dir)
    events = _read_csv(input_dir / "deal_events.csv")
    profiles = _read_csv(input_dir / "company_profiles.csv")
    briefs = _read_csv(input_dir / "recruiter_briefs.csv")
    rejections = []
    run_report = None
    if (input_dir / "rejections.csv").exists():
        rejections = _read_csv(input_dir / "rejections.csv")
    if (input_dir / "run_report.json").exists():
        run_report = (input_dir / "run_report.json").read_text()

    report_lines: list[str] = []
    report_lines.append("QA Report")
    report_lines.append("")

    def missingness(rows: list[dict[str, str]]) -> list[str]:
        if not rows:
            return ["(no rows)"]
        totals = Counter()
        missing = Counter()
        for row in rows:
            for key, value in row.items():
                totals[key] += 1
                if not value:
                    missing[key] += 1
        lines = []
        for key in sorted(totals):
            rate = (missing[key] / totals[key]) * 100
            lines.append(f"- {key}: {rate:.1f}% empty")
        return lines

    report_lines.append("Missingness (deal_events)")
    report_lines.extend(missingness(events))
    report_lines.append("")
    report_lines.append("Missingness (company_profiles)")
    report_lines.extend(missingness(profiles))
    report_lines.append("")

    low_conf = sorted(
        events,
        key=lambda r: float(r.get("confidence_score") or 0),
    )[:20]
    report_lines.append("Lowest confidence (top 20)")
    for row in low_conf:
        report_lines.append(f"- {row.get('company_name')} | {row.get('confidence_score')}")
    report_lines.append("")

    random.seed(42)
    sample = random.sample(events, min(10, len(events))) if events else []
    report_lines.append("Sample events (10)")
    for row in sample:
        report_lines.append(f"- {row.get('company_name')} | {row.get('source_urls')}")
    report_lines.append("")

    duplicate_keys = Counter(
        (row.get("company_name"), row.get("announced_date"), row.get("round_type"))
        for row in events
    )
    dupes = sum(1 for count in duplicate_keys.values() if count > 1)
    report_lines.append(f"Duplicates by simple key: {dupes}")

    source_noise = Counter()
    source_totals = Counter()
    for row in events:
        urls = row.get("source_urls", "")
        source = urls.split(";")[0] if urls else "unknown"
        source_totals[source] += 1
        if not row.get("amount") or not row.get("round_type"):
            source_noise[source] += 1
    report_lines.append("")
    report_lines.append("Per-source noise rate (missing amount/round)")
    for source, total in source_totals.items():
        rate = (source_noise[source] / total) * 100 if total else 0
        report_lines.append(f"- {source}: {rate:.1f}%")
    report_lines.append("")
    report_lines.append("Events per source")
    for source, total in source_totals.items():
        report_lines.append(f"- {source}: {total}")

    if rejections:
        stage_counts = Counter(row.get("stage", "unknown") for row in rejections)
        report_lines.append("")
        report_lines.append("Rejections by stage")
        for stage, count in stage_counts.items():
            report_lines.append(f"- {stage}: {count}")

    report_lines.append("")
    report_lines.append(f"Accepted events: {len(events)}")

    return "\n".join(report_lines)
