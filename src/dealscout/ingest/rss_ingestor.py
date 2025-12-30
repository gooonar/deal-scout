from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

import feedparser

from dealscout.config import SourceConfig
from dealscout.models import Article
from dealscout.utils.url import canonicalize_url, url_allowed


def _parse_published(entry: dict) -> datetime | None:
    if "published_parsed" in entry and entry["published_parsed"]:
        parts = entry["published_parsed"]
        return datetime(*parts[:6], tzinfo=timezone.utc)
    if "updated_parsed" in entry and entry["updated_parsed"]:
        parts = entry["updated_parsed"]
        return datetime(*parts[:6], tzinfo=timezone.utc)
    return None


def ingest_rss(source: SourceConfig, rss_url: str) -> tuple[list[Article], dict[str, int], list[str], list[str]]:
    feed = feedparser.parse(rss_url)
    fetched_at = datetime.now(timezone.utc)
    articles: list[Article] = []
    stats = {"items_seen": 0, "rejected_by_url_rules": 0}
    rejected_urls: list[str] = []
    accepted_urls: list[str] = []
    for entry in feed.entries:
        stats["items_seen"] += 1
        link = entry.get("link")
        title = entry.get("title", "").strip()
        if not link or not title:
            continue
        url = canonicalize_url(link)
        if not url_allowed(url, source):
            stats["rejected_by_url_rules"] += 1
            rejected_urls.append(url)
            continue
        accepted_urls.append(url)
        published = _parse_published(entry)
        summary = entry.get("summary")
        articles.append(
            Article(
                source_name=source.name,
                url=url,
                title=title,
                published_at=published,
                fetched_at=fetched_at,
                summary=summary,
            )
        )
    return articles, stats, rejected_urls, accepted_urls
