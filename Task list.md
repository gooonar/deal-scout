Task 0 — Repo bootstrap (must-do first)

Goal: Create a clean, runnable Python project with a CLI.

Instructions

Create a repo with:

pyproject.toml (use typer for CLI)

src/dealscout/ package layout

config/ folder for YAML

data/ folder ignored by git

tests/ folder

Add dependencies (pin versions):

typer, pyyaml, httpx, feedparser, trafilatura, beautifulsoup4 (or selectolax), pydantic, rapidfuzz, pytest

Add README.md with:

install instructions

how to run dealscout run

Add .gitignore (ignore data/, __pycache__/, .venv/, .pytest_cache/).

Acceptance checks

python -m dealscout --help works

python -m dealscout run --help works

Task 1 — Source configuration (YAML-driven)

Goal: All sources are configurable without code changes.

Instructions

Create config/sources.yaml with schema:

sources:
  - name: "VC News Daily"
    type: "rss"
    urls:
      - "RSS_URL_HERE"
    enabled: true
    rate_limit_per_domain_sec: 1.0

  - name: "TechCrunch Startups"
    type: "rss"
    urls:
      - "RSS_URL_HERE"
    enabled: true

  - name: "TechFundingNews SaaS"
    type: "html"
    urls:
      - "https://techfundingnews.com/category/saas/"
    enabled: true


Include your other VC sources as type: html with their URLs:

a16z investment/news page

BVP news page

Sequoia stories/news

Business Insider startups page (enable but tolerate failures)

YC directory for enrichment later (disabled for V1 unless easy)

Add a loader src/dealscout/config.py to parse YAML into typed objects.

Acceptance checks

Running dealscout doctor prints loaded sources + enabled count

Task 2 — HTTP fetcher with caching + crawl etiquette

Goal: Reliable fetching with retries, timeouts, caching, rate-limits.

Instructions

Implement src/dealscout/ingest/fetch.py:

fetch_url(url) -> Response(text, final_url, status_code, headers)

timeouts: connect=5s, read=20s

retries: 3 on {429, 500–599} with exponential backoff + jitter

user-agent set to DealScout/0.1 (...)

Implement per-domain rate limiter:

store last request time per domain

enforce rate_limit_per_domain_sec

Implement disk cache:

key: sha256(url)

store response body + metadata

TTL 24h (configurable)

Acceptance checks

Fetch the same URL twice → second time hits cache (log shows “cache_hit=true”)

429/5xx triggers retry with backoff (unit test with mocked responses)

Task 3 — RSS ingestor

Goal: Convert RSS feed items into normalized Article records.

Instructions

Implement src/dealscout/ingest/rss_ingestor.py:

Use feedparser to parse RSS

For each item: extract title, link, published (best effort), summary (optional)

Canonicalize URL (strip utm_*, fbclid, etc.)

Create Article model (src/dealscout/models.py):

article_id (uuid)

source_name

url

title

published_at (optional)

fetched_at

Persist article state to SQLite (Task 5 will build DB; for now can use JSON if needed, but prefer SQLite).

Acceptance checks

RSS ingestor returns non-empty list for at least one feed

URLs are canonicalized (tracking params removed)

Task 4 — HTML ingestor + main-text extraction

Goal: Fetch and extract readable article content from HTML sources.

Instructions

Implement src/dealscout/ingest/html_ingestor.py:

Fetch each configured HTML page

Extract links to candidate articles:

For V1: take first N (e.g., 20) unique links that match same-domain and look “article-like”

Avoid tag/category links

Fetch each candidate link and extract main text using trafilatura:

Save extracted text

Save title (from page or extractor)

Save published date if detected

Store raw HTML and extracted text under:

data/raw/{run_id}/...

data/text/{run_id}/...

Acceptance checks

For a known source page, ingestor extracts at least 5 candidate article URLs

Extracted text length > 500 characters for at least 1 article (fixture-based test)

Task 5 — SQLite state store (idempotency)

Goal: Make runs idempotent and enable dedupe.

Instructions

Create src/dealscout/store/db.py:

Initialize SQLite at data/state/state.db

Create tables:

articles(url PRIMARY KEY, source, fetched_at, title, published_at, content_hash, text_path)

events(event_id PRIMARY KEY, fingerprint, announced_date, company_norm, confidence, json_blob)

event_sources(event_id, url)

runs(run_id PRIMARY KEY, started_at, finished_at, stats_json)

Add functions:

article_seen(url) -> bool

upsert_article(...)

upsert_event(...)

attach_event_source(event_id, url)

Acceptance checks

First run ingests N new articles; second run with same inputs ingests 0 new articles

DB file created and populated

Task 6 — Deal detection (rule-based V1)

Goal: Identify which articles are deal/funding related without ML.

Instructions

Implement src/dealscout/extract/detect.py:

Input: title + extracted_text

Output: is_deal: bool, event_type_guess

Use keyword patterns:

funding: raised, round, seed, series, financing, led by, backed by

acquisition: acquired, acquisition, merger, bought, purchase

Add a denylist to reduce noise:

“opinion”, “how to”, “podcast”, “interview” unless deal keywords present

Acceptance checks

Fixture tests: one funding article → true; one opinion article → false

Task 7 — Structured extraction to Pydantic schema (V1 heuristic)

Goal: Extract DealEvent fields using deterministic parsing first (no paid APIs).

Instructions

Define Pydantic models in src/dealscout/extract/schemas.py:

DealEvent, CompanyProfile, RecruiterBrief

Implement src/dealscout/extract/parse_event.py:

Extract:

company_name (from title patterns like “X raises …”)

round_type (Seed/Series A/B/C…)

amount + currency (regex for $/£/€)

lead_investors and other_investors (patterns “led by”, “participation from”)

announced_date (use published_at else today)

Create evidence_snippets by capturing the matched substring and a small surrounding window

Implement confidence scoring function:

deterministic scoring rules from the PRD

Acceptance checks

Given fixture text “Company X raised $25M Series A led by Y” → correct fields extracted

Evidence snippet contains “$25M” and “led by”

Note: This gets you a functional baseline. If later you want an LLM extractor, it can replace/augment parse_event.py.

Task 8 — Normalization + dedupe + merge

Goal: Merge duplicate events across sources into one.

Instructions

Implement normalization in src/dealscout/dedupe/normalize.py:

remove suffixes (inc, ltd, limited, gmbh)

lower + strip punctuation

Implement fingerprinting in src/dealscout/dedupe/fingerprint.py:

(company_norm, round_type|unknown, amount|unknown, iso_week(announced_date))

Implement merge logic:

If fingerprint matches existing event:

merge source_urls

prefer higher confidence fields

keep union of investors

Persist merged result to DB.

Acceptance checks

Two events with same company/round/week from different sources produce 1 output event with 2 sources

Task 9 — GTM classification + recruiter brief generation

Goal: Add recruiting value beyond the raw funding record.

Instructions

Implement src/dealscout/extract/classify_gtm.py:

Simple rules:

If source category says SaaS or text contains “B2B” / “enterprise” etc.

Else “Other/Unknown”

Stage → hiring likelihood mapping:

Series A/B: High

Seed: Medium

Pre-seed/unknown: Low–Medium

Implement src/dealscout/extract/recruiter_brief.py:

event_summary: 1 sentence

why_it_matters: 2–4 bullets based on stage/amount

likely_roles_next_90_days: stage-based role list

recommended_next_actions: 3 bullets

Acceptance checks

Series A event generates “High” hiring likelihood and contains GTM roles like “Head of Sales / VP Sales”

Task 10 — CSV output writer (three files)

Goal: Produce PRD-compliant CSV outputs.

Instructions

Implement src/dealscout/output/csv_writer.py:

Write:

deal_events.csv

company_profiles.csv

recruiter_briefs.csv

Use ; for list serialization

Replace newlines in text fields with spaces

Deterministic ordering

Output layout:

data/out/YYYY-MM-DD/…

data/out/latest/… (copy/symlink)

Acceptance checks

CSVs have correct headers and at least one row after ingesting fixtures

Re-running with same fixtures produces byte-identical CSVs

Task 11 — Run report + logging

Goal: Easy debugging now, essential on VM later.

Instructions

Add structured logs with fields: run_id, source, url, stage, status, error

Implement src/dealscout/output/run_report.py to write run_report.json including:

counts

failures per source

dedupe merges

cache hits

Acceptance checks

Each run writes run_report.json

Errors in one source do not stop the run

Task 12 — CLI wiring

Goal: One command runs the whole pipeline.

Instructions

Implement src/dealscout/cli.py with Typer:

run --config config/sources.yaml --out data/out

doctor (validate sources load + fetch test first URL per source)

run executes pipeline steps:

ingest (rss/html)

detect

parse

dedupe

classify/brief

write CSVs + run report

Acceptance checks

python -m dealscout run completes successfully on local machine

doctor reports reachable/unreachable sources cleanly

Definition of Done for V1

Fully local runnable pipeline

Uses only free sources

Deduped funding/deal events

Produces the 3 CSVs + run report

Has fixture-based tests covering ingest, extraction, dedupe, CSV determinism

Implementation note (important)

For V1, Codex should prioritize RSS sources first (least brittle). HTML link extraction will vary by site; implement it conservatively and fail-soft.