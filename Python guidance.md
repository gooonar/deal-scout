Python stack recommendation
Core libraries (reliable + common)

HTTP: httpx (timeouts, retries play nicely) or requests if you prefer simplest

RSS: feedparser

HTML parsing: selectolax (fast) or beautifulsoup4

Main-text extraction: trafilatura (very strong for news pages)

Data validation: pydantic (schemas + type coercion)

Fuzzy matching (dedupe): rapidfuzz

Storage (state): sqlite3 (built-in) + small wrapper, or tinydb if you want JSON-only

CLI: typer (clean command line UX)

Logging: stdlib logging + JSON formatter (or structlog)

This is all local-friendly and VM-friendly later.

Local execution best practices
1) Make it a CLI app from day 1

Codex should build a command like:

python -m dealscout run --config config/sources.yaml --out data/out

python -m dealscout backfill --days 30

python -m dealscout doctor (sanity checks on sources)

This avoids “mystery scripts” and ports cleanly to a VM/cron.

2) Use a virtual environment + pinned deps

Use uv (fast) or pip-tools/poetry

Always pin versions to avoid breakage

Deliverables:

pyproject.toml

requirements.lock (or uv.lock)

3) Strict timeouts and retries everywhere

Default suggestions:

connect timeout: 5s

read timeout: 20s

retries: 3 with exponential backoff + jitter

treat 429/5xx as retryable; 403/401 not retryable

4) Cache responses locally

On local machine, caching saves you from:

rate limiting

repeated downloads during dev

Implementation:

simple disk cache keyed by URL hash in data/cache/

cache TTL 24h (configurable)

5) Respect crawl etiquette

User-Agent: "DealScout/0.1 (contact: you@company.com)"

Per-domain rate limit: 1 request/sec (configurable)

Stop crawling a domain if repeated failures exceed threshold for the run

Data/state management (local now, VM later)
Use SQLite for “state” and dedupe

SQLite is ideal because it’s:

local-file based

fast enough

easy to migrate later (copy the .db file)

Minimum tables:

articles(url PRIMARY KEY, source, fetched_at, title, published_at, content_hash, content_text_path)

events(event_id PRIMARY KEY, fingerprint, company_norm, announced_date, json_blob, confidence)

event_sources(event_id, url) (many-to-many)

runs(run_id PRIMARY KEY, started_at, finished_at, stats_json)

This makes idempotency easy:

If article URL already seen → skip

If content hash unchanged → skip re-extraction

Extraction best practices in Python
1) Always validate with Pydantic models

Codex should create:

DealEvent model

CompanyProfile model

RecruiterBrief model

Rules:

never write to CSV until validated

never accept missing required fields

2) Evidence-first extraction

For fields like amount/round/investors/date:

store evidence_snippets containing the literal substring

if no evidence found → lower confidence and/or omit field

3) Deterministic confidence score

Codex should implement a simple scoring function (no ML needed):

deterministic rules

store breakdown in run report (optional but useful)

Dedupe best practices (rapidfuzz)
Normalize consistently

Codex should implement:

normalize_company_name()

normalize_investor_name()

canonicalize_url()

Fingerprint with “date window”

Funding announcements often re-post:

fingerprint on (company_norm, round_type|unknown, amount|unknown, iso_week(announced_date))

Merge rules

union: source_urls

prefer: higher confidence for conflicting fields

keep: merged_from_event_ids for audit

CSV output best practices (for recruiter workflows)
Stable formatting rules

Use UTF-8

Always write headers

Sort rows deterministically: announced_date desc, company_name asc

Serialize lists using ; delimiter

Remove newlines from text fields (replace with spaces)

Output folder layout

data/out/YYYY-MM-DD/deal_events.csv

data/out/YYYY-MM-DD/company_profiles.csv

data/out/YYYY-MM-DD/recruiter_briefs.csv

data/out/YYYY-MM-DD/run_report.json

Also write “latest” copies:

data/out/latest/deal_events.csv etc.

This makes it easy to attach to emails / import to CRM.

Testing best practices (local dev)
Use pytest + fixtures

Codex should add:

/tests/fixtures/rss/*.xml

/tests/fixtures/html/*.html

/tests/fixtures/extracted/*.json

Tests to include early:

URL canonicalization removes tracking params

RSS parsing returns expected items

HTML → main-text extraction produces non-trivial text

Pydantic validation fails on malformed outputs

Dedupe merges two sources into one event

CSV writer produces stable output (same fixture input → identical CSV bytes)

Observability (simple but essential)
Structured logging

Codex should use JSON logs or at least consistent log fields:

run_id, source, url, stage, status, error

Run report

Always produce run_report.json containing:

counts per stage

failures by source

slowest domains

dedupe stats

This is what you’ll use to debug once it’s on a VM.

VM migration readiness (design now so it’s painless later)

If Codex follows the above, moving to a VM becomes:

copy repo + .env

schedule dealscout run via cron/systemd

persist data/state.db and data/cache/ on a mounted disk

No redesign required.