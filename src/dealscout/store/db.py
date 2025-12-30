from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class StateStore:
    def __init__(self, db_path: str | Path = "data/state/state.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                url TEXT PRIMARY KEY,
                source TEXT,
                fetched_at TEXT,
                title TEXT,
                published_at TEXT,
                content_hash TEXT,
                text_path TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                fingerprint TEXT,
                announced_date TEXT,
                company_norm TEXT,
                confidence REAL,
                json_blob TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS event_sources (
                event_id TEXT,
                url TEXT,
                UNIQUE(event_id, url)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                started_at TEXT,
                finished_at TEXT,
                stats_json TEXT
            )
            """
        )
        self.conn.commit()

    def article_seen(self, url: str) -> bool:
        cur = self.conn.cursor()
        cur.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
        return cur.fetchone() is not None

    def upsert_article(
        self,
        *,
        url: str,
        source: str,
        fetched_at: str,
        title: str,
        published_at: str | None,
        content_hash: str | None,
        text_path: str | None,
    ) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO articles (url, source, fetched_at, title, published_at, content_hash, text_path)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                source=excluded.source,
                fetched_at=excluded.fetched_at,
                title=excluded.title,
                published_at=excluded.published_at,
                content_hash=excluded.content_hash,
                text_path=excluded.text_path
            """,
            (url, source, fetched_at, title, published_at, content_hash, text_path),
        )
        self.conn.commit()

    def upsert_event(
        self,
        *,
        event_id: str,
        fingerprint: str,
        announced_date: str,
        company_norm: str,
        confidence: float,
        payload: dict[str, Any],
    ) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO events (event_id, fingerprint, announced_date, company_norm, confidence, json_blob)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(event_id) DO UPDATE SET
                fingerprint=excluded.fingerprint,
                announced_date=excluded.announced_date,
                company_norm=excluded.company_norm,
                confidence=excluded.confidence,
                json_blob=excluded.json_blob
            """,
            (event_id, fingerprint, announced_date, company_norm, confidence, json.dumps(payload)),
        )
        self.conn.commit()

    def attach_event_source(self, event_id: str, url: str) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT OR IGNORE INTO event_sources (event_id, url)
            VALUES (?, ?)
            """,
            (event_id, url),
        )
        self.conn.commit()

    def record_run(self, run_id: str, started_at: str, finished_at: str, stats: dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO runs (run_id, started_at, finished_at, stats_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                finished_at=excluded.finished_at,
                stats_json=excluded.stats_json
            """,
            (run_id, started_at, finished_at, json.dumps(stats)),
        )
        self.conn.commit()

    def find_events_by_fingerprint(self, fingerprint: str) -> list[sqlite3.Row]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM events WHERE fingerprint = ?", (fingerprint,))
        return cur.fetchall()

    def close(self) -> None:
        self.conn.close()
