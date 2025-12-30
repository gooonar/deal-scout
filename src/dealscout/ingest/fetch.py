from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from dealscout.utils.text import sha256_hex

USER_AGENT = "DealScout/0.1 (contact: you@company.com)"
DEFAULT_TIMEOUT = httpx.Timeout(20.0, connect=5.0)
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

_last_request: dict[str, float] = {}


@dataclass
class FetchResponse:
    text: str
    final_url: str
    status_code: int
    headers: dict[str, Any]
    cache_hit: bool


def _rate_limit(url: str, rate_limit_sec: float) -> None:
    if rate_limit_sec <= 0:
        return
    domain = urlparse(url).netloc
    now = time.monotonic()
    last = _last_request.get(domain, 0.0)
    elapsed = now - last
    if elapsed < rate_limit_sec:
        time.sleep(rate_limit_sec - elapsed)
    _last_request[domain] = time.monotonic()


def _cache_paths(cache_dir: Path, url: str) -> tuple[Path, Path]:
    key = sha256_hex(url)
    return cache_dir / f"{key}.json", cache_dir / f"{key}.txt"


def _read_cache(cache_dir: Path, url: str, ttl_sec: int) -> FetchResponse | None:
    meta_path, body_path = _cache_paths(cache_dir, url)
    if not meta_path.exists() or not body_path.exists():
        return None
    meta = json.loads(meta_path.read_text())
    age = time.time() - meta.get("fetched_at", 0)
    if age > ttl_sec:
        return None
    return FetchResponse(
        text=body_path.read_text(),
        final_url=meta.get("final_url", url),
        status_code=meta.get("status_code", 200),
        headers=meta.get("headers", {}),
        cache_hit=True,
    )


def _write_cache(cache_dir: Path, url: str, response: FetchResponse) -> None:
    meta_path, body_path = _cache_paths(cache_dir, url)
    meta = {
        "fetched_at": time.time(),
        "final_url": response.final_url,
        "status_code": response.status_code,
        "headers": response.headers,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=True))
    body_path.write_text(response.text)


def fetch_url(
    url: str,
    *,
    rate_limit_per_domain_sec: float = 1.0,
    cache_ttl_sec: int = 86400,
    cache_dir: str | Path = "data/cache",
) -> FetchResponse:
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    cached = _read_cache(cache_dir, url, cache_ttl_sec)
    if cached:
        return cached

    _rate_limit(url, rate_limit_per_domain_sec)

    headers = {"User-Agent": USER_AGENT}
    attempt = 0
    backoff = 1.0
    with httpx.Client(headers=headers, timeout=DEFAULT_TIMEOUT, follow_redirects=True) as client:
        while True:
            attempt += 1
            resp = client.get(url)
            if resp.status_code not in RETRYABLE_STATUS or attempt >= 3:
                result = FetchResponse(
                    text=resp.text,
                    final_url=str(resp.url),
                    status_code=resp.status_code,
                    headers=dict(resp.headers),
                    cache_hit=False,
                )
                _write_cache(cache_dir, url, result)
                return result
            jitter = random.uniform(0.0, 0.5)
            time.sleep(backoff + jitter)
            backoff *= 2.0
