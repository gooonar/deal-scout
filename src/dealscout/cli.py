from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import typer

from dealscout.config import load_sources
from dealscout.dedupe.fingerprint import make_fingerprint
from dealscout.dedupe.merge import merge_events
from dealscout.dedupe.normalize import normalize_company_name
from dealscout.extract.classify_gtm import classify_company
from dealscout.extract.confidence import compute_confidence
from dealscout.extract.detect import detect_deal
from dealscout.extract.parse_event import parse_event
from dealscout.extract.recruiter_brief import build_recruiter_brief
from dealscout.extract.sanity import is_sane
from dealscout.ingest.html_ingestor import ingest_html_source
from dealscout.ingest.rss_ingestor import ingest_rss
from dealscout.models import DealEvent
from dealscout.output.csv_writer import (
    write_company_profiles,
    write_deal_events,
    write_rejections,
    write_recruiter_briefs,
)
from dealscout.output.run_report import write_run_report
from dealscout.enrich.product_summary import extract_product_summary
from dealscout.enrich.website import extract_website
from dealscout.llm.client import LLMClient
from dealscout.llm.agent_processor import AgentProcessor
from dealscout.llm.guardrails import apply_guardrails
from dealscout.llm.schema import ArticleForLLM
from dealscout.llm.settings import load_settings
from dealscout.qa.report import generate_report
from dealscout.store.db import StateStore
from dealscout.utils.logging import get_logger
from dealscout.utils.text import sha256_hex

app = typer.Typer(add_completion=False)
logger = get_logger("dealscout")


def _process_event(
    event: DealEvent,
    url: str,
    source_name: str,
    published_at: datetime | None,
    confidence_threshold: float,
    stats: dict[str, Any],
    events_by_fingerprint: dict[str, DealEvent],
    store: StateStore,
    record_rejection: Any,
    title: str,
) -> None:
    """Helper function to process an extracted event."""
    event.source_urls = sorted(set(event.source_urls + [url]))
    if not event.source_evidence:
        event.source_evidence = event.evidence_snippets
    event.confidence_score = compute_confidence(event)
    if event.confidence_score < confidence_threshold:
        record_rejection("confidence", source_name, url, title, "below_threshold")
        return

    stats["extracted_events"] += 1
    stats["sources"][source_name]["deals_extracted"] += 1
    fingerprint = make_fingerprint(
        company_name=event.company_name,
        round_type=event.round_type,
        amount=event.amount,
        announced_date=event.announced_date,
    )

    existing_rows = store.find_events_by_fingerprint(fingerprint)
    if existing_rows:
        existing_event = DealEvent.model_validate(json.loads(existing_rows[0]["json_blob"]))
        event = merge_events(existing_event, event)
        event.event_id = existing_event.event_id
    if fingerprint in events_by_fingerprint:
        event = merge_events(events_by_fingerprint[fingerprint], event)

    events_by_fingerprint[fingerprint] = event
    store.upsert_event(
        event_id=event.event_id,
        fingerprint=fingerprint,
        announced_date=event.announced_date.isoformat(),
        company_norm=normalize_company_name(event.company_name),
        confidence=event.confidence_score,
        payload=event.model_dump(mode="json"),
    )
    store.attach_event_source(event.event_id, url)


@app.command()
def doctor(config: str = "config/sources.yaml") -> None:
    sources = load_sources(config)
    enabled = [s for s in sources if s.enabled]
    typer.echo(f"Loaded {len(sources)} sources ({len(enabled)} enabled)")
    for source in enabled:
        typer.echo(f"- {source.name} ({source.type}) -> {len(source.urls)} urls")


@app.command()
def run(
    config: str = "config/sources.yaml",
    out: str = "data/out",
    llm_enabled: bool = typer.Option(True, "--llm-enabled/--no-llm"),
    llm_dry_run: bool = typer.Option(False, "--llm-dry-run"),
    max_articles: int = typer.Option(0, "--max-articles"),
    fail_fast: bool = typer.Option(False, "--fail-fast"),
    confidence_threshold: float = typer.Option(0.6, "--confidence-threshold"),
    use_agents: bool = typer.Option(True, "--use-agents/--no-agents"),
    num_agents: int = typer.Option(3, "--num-agents"),
    rate_limit_per_minute: int = typer.Option(50, "--rate-limit-per-minute"),
    batch_size: int = typer.Option(10, "--batch-size"),
) -> None:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    started_at = datetime.now(timezone.utc).isoformat()
    sources = load_sources(config)
    store = StateStore()

    llm_client: LLMClient | None = None
    agent_processor: AgentProcessor | None = None
    llm_settings = None

    if llm_enabled:
        try:
            llm_settings = load_settings()
            if use_agents:
                agent_processor = AgentProcessor(
                    settings=llm_settings,
                    num_agents=num_agents,
                    rate_limit_per_minute=rate_limit_per_minute,
                )
                logger.info("agent_processor_initialized", {
                    "num_agents": num_agents,
                    "rate_limit_per_minute": rate_limit_per_minute,
                    "batch_size": batch_size,
                })
            else:
                llm_client = LLMClient(llm_settings)
        except Exception as exc:  # noqa: BLE001
            logger.error("llm_init_failed", {"error": str(exc)})
            if fail_fast:
                raise
            llm_enabled = False

    stats: dict[str, Any] = {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": None,
        "fetched_articles": 0,
        "extracted_events": 0,
        "deduped_events": 0,
        "failed_extractions": 0,
        "cache_hits": 0,
        "links_found": 0,
        "candidates_fetched": 0,
        "rejected_by_url_rules": 0,
        "rejected_by_sanity": 0,
        "rejections_by_stage": {},
        "sources": {},
    }

    rejections: list[dict[str, str]] = []
    events_by_fingerprint: dict[str, DealEvent] = {}
    raw_text_by_url: dict[str, str] = {}
    url_to_source: dict[str, str] = {}

    def record_rejection(stage: str, source: str, url: str, title: str, reason: str) -> None:
        rejections.append(
            {"source": source, "url": url, "title": title, "reason": reason, "stage": stage}
        )
        stats["rejections_by_stage"][stage] = stats["rejections_by_stage"].get(stage, 0) + 1
        if source in stats["sources"]:
            source_rej = stats["sources"][source].setdefault("rejections", {})
            source_rej[stage] = source_rej.get(stage, 0) + 1

    for source in sources:
        if not source.enabled:
            continue
        source_stats = {
            "links_found": 0,
            "candidates_fetched": 0,
            "rejected_by_url_rules": 0,
            "rejected_by_sanity": 0,
            "deals_detected": 0,
            "deals_extracted": 0,
            "failures": 0,
            "articles": 0,
            "accepted_urls": [],
        }
        try:
            if source.type == "rss":
                for url in source.urls:
                    articles, rss_stats, rejected_urls, accepted_urls = ingest_rss(source, url)
                    source_stats["rejected_by_url_rules"] += rss_stats.get("rejected_by_url_rules", 0)
                    for rejected in rejected_urls:
                        record_rejection("url_filter", source.name, rejected, "", "url_rules")
                    source_stats["accepted_urls"].extend(accepted_urls[:20])
                    for article in articles[: source.max_items_per_run]:
                        if store.article_seen(article.url):
                            continue
                        source_stats["articles"] += 1
                        stats["fetched_articles"] += 1
                        content_hash = sha256_hex(article.summary or article.title)
                        store.upsert_article(
                            url=article.url,
                            source=article.source_name,
                            fetched_at=article.fetched_at.isoformat(),
                            title=article.title,
                            published_at=article.published_at.isoformat() if article.published_at else None,
                            content_hash=content_hash,
                            text_path=article.text_path,
                        )
                        raw_text_by_url[article.url] = article.summary or ""
                        url_to_source[article.url] = source.name
            elif source.type == "html":
                for url in source.urls:
                    articles, html_stats = ingest_html_source(
                        source.name,
                        url,
                        run_id,
                        source,
                        rate_limit_per_domain_sec=source.rate_limit_per_domain_sec,
                        max_links=source.max_links_per_run,
                    )
                    stats["cache_hits"] += html_stats.get("cache_hits", 0)
                    stats["links_found"] += html_stats.get("links_found", 0)
                    stats["candidates_fetched"] += html_stats.get("candidates_fetched", 0)
                    stats["rejected_by_url_rules"] += html_stats.get("rejected_by_url_rules", 0)
                    source_stats["links_found"] += html_stats.get("links_found", 0)
                    source_stats["candidates_fetched"] += html_stats.get("candidates_fetched", 0)
                    source_stats["rejected_by_url_rules"] += html_stats.get("rejected_by_url_rules", 0)
                    source_stats["accepted_urls"].extend(html_stats.get("accepted_urls", [])[:20])
                    for rejected in html_stats.get("rejected_urls", []):
                        record_rejection("url_filter", source.name, rejected.get("url", ""), "", rejected.get("reason", "url_rules"))
                    for article in articles:
                        if store.article_seen(article.url):
                            continue
                        source_stats["articles"] += 1
                        stats["fetched_articles"] += 1
                        text = ""
                        if article.text_path and Path(article.text_path).exists():
                            text = Path(article.text_path).read_text()
                        content_hash = sha256_hex(text or article.title)
                        store.upsert_article(
                            url=article.url,
                            source=article.source_name,
                            fetched_at=article.fetched_at.isoformat(),
                            title=article.title,
                            published_at=article.published_at.isoformat() if article.published_at else None,
                            content_hash=content_hash,
                            text_path=article.text_path,
                        )
                        raw_text_by_url[article.url] = text
                        url_to_source[article.url] = source.name
            stats["sources"][source.name] = source_stats
        except Exception as exc:  # noqa: BLE001
            logger.error("source_failed", {
                "source": source.name,
                "stage": "ingest",
                "status": "fail",
                "error": str(exc),
            })
            source_stats["failures"] += 1
            stats["sources"][source.name] = source_stats
            if fail_fast:
                raise
            continue

    # Prepare articles for processing
    articles_to_process = []
    article_metadata = {}

    processed = 0
    for url, text in raw_text_by_url.items():
        if max_articles and processed >= max_articles:
            break
        processed += 1

        source_name = url_to_source.get(url, "unknown")
        source_cfg = next((s for s in sources if s.name == source_name), None)
        title = ""
        cur = store.conn.cursor()
        cur.execute("SELECT title, published_at FROM articles WHERE url = ?", (url,))
        row = cur.fetchone()
        published_at = None
        if row:
            title = row["title"]
            if row["published_at"]:
                try:
                    published_at = datetime.fromisoformat(row["published_at"])
                except ValueError:
                    published_at = None

        if source_cfg and not is_sane(title, text, source_cfg):
            stats["rejected_by_sanity"] += 1
            stats["sources"][source_cfg.name]["rejected_by_sanity"] += 1
            record_rejection("sanity", source_cfg.name, url, title, "sanity_failed")
            continue

        if llm_dry_run:
            record_rejection("llm", source_name, url, title, "llm_dry_run")
            continue

        # Store metadata for later processing
        article_metadata[url] = {
            "source_name": source_name,
            "source_cfg": source_cfg,
            "title": title,
            "published_at": published_at,
        }

        # Create article object
        article = ArticleForLLM(url=url, title=title, text=text)
        articles_to_process.append(article)

    # Process articles using agent-based batch processing or sequential processing
    if llm_enabled and agent_processor and articles_to_process:
        logger.info("processing_with_agents", {"total_articles": len(articles_to_process)})

        # Process in batches
        for i in range(0, len(articles_to_process), batch_size):
            batch = articles_to_process[i:i + batch_size]
            logger.info("processing_batch", {
                "batch_num": i // batch_size + 1,
                "batch_size": len(batch),
                "total_batches": (len(articles_to_process) + batch_size - 1) // batch_size,
            })

            batch_results = agent_processor.process_batch(batch, fail_fast=fail_fast)

            # Process results
            for url, result in batch_results.items():
                metadata = article_metadata[url]
                source_name = metadata["source_name"]
                source_cfg = metadata["source_cfg"]
                title = metadata["title"]
                published_at = metadata["published_at"]

                if not result["success"]:
                    stats["failed_extractions"] += 1
                    record_rejection("llm", source_name, url, title, f"llm_error:{result['error']}")
                    continue

                decision = result["decision"]
                if not decision.is_deal or not decision.event:
                    record_rejection("llm", source_name, url, title, decision.reason_if_false or "not_deal")
                    continue

                stats["sources"][source_name]["deals_detected"] += 1
                decision, reasons, rejected = apply_guardrails(decision)
                if rejected or not decision.is_deal or not decision.event:
                    record_rejection("guardrails", source_name, url, title, ";".join(reasons) or "guardrails_failed")
                    continue

                event = decision.event
                _process_event(
                    event, url, source_name, published_at, confidence_threshold,
                    stats, events_by_fingerprint, store, record_rejection, title
                )

    elif llm_enabled and llm_client and articles_to_process:
        # Sequential processing (original behavior)
        for article in articles_to_process:
            metadata = article_metadata[article.url]
            source_name = metadata["source_name"]
            source_cfg = metadata["source_cfg"]
            title = metadata["title"]
            published_at = metadata["published_at"]

            try:
                decision = llm_client.classify_and_extract(article)
            except Exception as exc:  # noqa: BLE001
                stats["failed_extractions"] += 1
                record_rejection("llm", source_name, article.url, title, f"llm_error:{exc}")
                if fail_fast:
                    raise
                continue

            if not decision.is_deal or not decision.event:
                record_rejection("llm", source_name, article.url, title, decision.reason_if_false or "not_deal")
                continue

            decision, reasons, rejected = apply_guardrails(decision)
            if rejected or not decision.is_deal or not decision.event:
                record_rejection("guardrails", source_name, article.url, title, ";".join(reasons) or "guardrails_failed")
                continue

            event = decision.event
            _process_event(
                event, article.url, source_name, published_at, confidence_threshold,
                stats, events_by_fingerprint, store, record_rejection, title
            )

    else:
        # Fallback to regex-based processing when LLM is disabled or no articles to process
        for article in articles_to_process:
            metadata = article_metadata[article.url]
            source_name = metadata["source_name"]
            source_cfg = metadata["source_cfg"]
            title = metadata["title"]
            published_at = metadata["published_at"]
            is_deal, event_type = detect_deal(title, article.text)
            if not is_deal or not event_type:
                record_rejection("regex", source_name, article.url, title, "regex_not_deal")
                continue
            stats["sources"][source_name]["deals_detected"] += 1
            try:
                event = parse_event(
                    title=title,
                    text=article.text,
                    event_type=event_type,
                    source_url=article.url,
                    published_at=published_at,
                )
            except Exception as exc:  # noqa: BLE001
                stats["failed_extractions"] += 1
                record_rejection("extract", source_name, article.url, title, f"parse_error:{exc}")
                if fail_fast:
                    raise
                continue

            _process_event(
                event, article.url, source_name, published_at, confidence_threshold,
                stats, events_by_fingerprint, store, record_rejection, title
            )

    deduped_events = list(events_by_fingerprint.values())
    stats["deduped_events"] = len(deduped_events)

    profiles = []
    briefs = []
    for event in deduped_events:
        text = ""
        for url in event.source_urls:
            if url in raw_text_by_url:
                text = raw_text_by_url[url]
                break
        website = extract_website(text, event.source_urls[0], event.company_name) if text else None
        product_summary = extract_product_summary(text) if text else None
        profiles.append(classify_company(event, text, website=website, product_summary=product_summary))
        if event.confidence_score >= confidence_threshold:
            briefs.append(build_recruiter_brief(event))

    out_dir = Path(out)
    dated = out_dir / datetime.now(timezone.utc).strftime("%Y-%m-%d")
    latest = out_dir / "latest"

    finished_at = datetime.now(timezone.utc).isoformat()
    stats["finished_at"] = finished_at

    write_deal_events(dated / "deal_events.csv", deduped_events)
    write_company_profiles(dated / "company_profiles.csv", profiles)
    write_recruiter_briefs(dated / "recruiter_briefs.csv", briefs)
    write_rejections(dated / "rejections.csv", rejections)
    write_run_report(dated / "run_report.json", stats)

    latest.mkdir(parents=True, exist_ok=True)
    for name in [
        "deal_events.csv",
        "company_profiles.csv",
        "recruiter_briefs.csv",
        "rejections.csv",
        "run_report.json",
    ]:
        target = latest / name
        target.write_text((dated / name).read_text())

    store.record_run(run_id, started_at, finished_at, stats)
    store.close()

    typer.echo(f"Run complete: {len(deduped_events)} events")


@app.command()
def qa(input_dir: str = "data/out/latest") -> None:
    report = generate_report(input_dir)
    typer.echo(report)
