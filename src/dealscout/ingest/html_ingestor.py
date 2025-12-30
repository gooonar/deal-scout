from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup
from trafilatura import extract, extract_metadata

import re

from dealscout.config import SourceConfig
from dealscout.ingest.fetch import fetch_url
from dealscout.models import Article
from dealscout.utils.text import flatten_text, sha256_hex
from dealscout.utils.url import canonicalize_url, url_allowed


ARTICLE_DATE_REGEX = re.compile(r"/\d{4}/\d{2}/\d{2}/")
STOP_SLUGS = {
    "",
    "news",
    "news-content",
    "portfolio",
    "team",
    "connect",
    "search",
    "terms",
    "privacy",
    "about",
    "sitemap",
    "category",
    "tags",
    "tag",
    "author",
    "show",
    "press",
    "events",
    "guides",
}


def _looks_article_like(path: str, source: SourceConfig) -> bool:
    if path.count("/") < 2:
        return False
    if ARTICLE_DATE_REGEX.search(path):
        return True
    slug = path.rstrip("/").split("/")[-1]
    if slug.lower() in STOP_SLUGS:
        return False
    if len(slug) >= 20:
        return True
    if source.allow_regex and any(re.search(pattern, path) for pattern in source.allow_regex):
        return True
    return False


def _extract_links(
    base_url: str,
    html: str,
    source: SourceConfig,
    max_links: int,
) -> tuple[list[str], dict[str, int], list[dict[str, str]], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(base_url).netloc
    links: list[str] = []
    stats = {"links_found": 0, "rejected_by_url_rules": 0}
    rejected: list[dict[str, str]] = []
    accepted: list[str] = []
    for a in soup.find_all("a", href=True):
        stats["links_found"] += 1
        href = urljoin(base_url, a["href"])
        parsed = urlparse(href)
        if parsed.netloc != base_domain and parsed.netloc not in source.allow_domains:
            continue
        url = canonicalize_url(href)
        if not url_allowed(url, source):
            stats["rejected_by_url_rules"] += 1
            rejected.append({"url": url, "reason": "url_rules"})
            continue
        if not _looks_article_like(parsed.path, source):
            rejected.append({"url": url, "reason": "candidate_filter"})
            continue
        if url not in links:
            links.append(url)
            accepted.append(url)
        if len(links) >= max_links:
            break
    return links, stats, rejected, accepted


def _write_artifact(base_dir: Path, filename: str, content: str) -> Path:
    base_dir.mkdir(parents=True, exist_ok=True)
    path = base_dir / filename
    path.write_text(content)
    return path


def ingest_html_source(
    source_name: str,
    source_url: str,
    run_id: str,
    source: SourceConfig,
    *,
    max_links: int = 20,
    rate_limit_per_domain_sec: float = 1.0,
) -> tuple[list[Article], dict[str, int]]:
    stats = {"cache_hits": 0, "fetched": 0}
    index_resp = fetch_url(source_url, rate_limit_per_domain_sec=rate_limit_per_domain_sec)
    stats["cache_hits"] += 1 if index_resp.cache_hit else 0
    stats["fetched"] += 1
    links, link_stats, rejected_urls, accepted_urls = _extract_links(
        index_resp.final_url,
        index_resp.text,
        source,
        max_links,
    )
    stats.update(link_stats)
    stats["candidates_fetched"] = len(links)
    stats["rejected_urls"] = rejected_urls
    stats["accepted_urls"] = accepted_urls
    articles: list[Article] = []
    fetched_at = datetime.now(timezone.utc)

    for link in links:
        resp = fetch_url(link, rate_limit_per_domain_sec=rate_limit_per_domain_sec)
        stats["cache_hits"] += 1 if resp.cache_hit else 0
        stats["fetched"] += 1
        raw_dir = Path("data/raw") / run_id
        text_dir = Path("data/text") / run_id
        raw_name = f"{sha256_hex(link)}.html"
        text_name = f"{sha256_hex(link)}.txt"
        _write_artifact(raw_dir, raw_name, resp.text)

        metadata = extract_metadata(resp.text)
        title = metadata.title if metadata and metadata.title else ""
        published_at = None
        if metadata and metadata.date:
            try:
                published_at = datetime.fromisoformat(metadata.date).replace(tzinfo=timezone.utc)
            except ValueError:
                published_at = None

        main_text = extract(resp.text) or ""
        main_text = main_text.strip()
        if main_text:
            _write_artifact(text_dir, text_name, main_text)
            text_path = str(text_dir / text_name)
        else:
            text_path = None

        if not title:
            title = link

        articles.append(
            Article(
                source_name=source_name,
                url=link,
                title=flatten_text(title),
                published_at=published_at,
                fetched_at=fetched_at,
                summary=None,
                text_path=text_path,
            )
        )

    return articles, stats
