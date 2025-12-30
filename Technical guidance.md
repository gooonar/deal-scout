Technical principles (what “good” looks like)

Config-driven, not hardcoded

All sources live in a config file (YAML/JSON): name, type (rss/html), entry URL(s), crawl frequency, parsing hints.

Adding/removing a source should not require code changes.

Deterministic outputs

Same inputs → same CSVs.

Avoid non-determinism in ordering: always sort by announced_date desc, company_name asc.

Traceability

Every record must link back to source URLs and store evidence snippets.

Keep raw article text (or extracted main content) for debugging.

Fail-soft ingestion

One broken site must not break the entire run.

Partial success should still produce CSVs + a clear run report.

Polite crawling

Respect robots.txt where feasible, set a clear User-Agent, apply rate limits, exponential backoff, and caching.

Schema-first extraction

Treat LLM extraction as untrusted. Validate everything with strict schemas and repair loops.

Recommended architecture
Components

Ingestion layer

RSS fetcher

HTML fetcher + readable content extractor

Detection + extraction

Funding/deal classifier

Structured extractor (LLM-to-schema)

Entity resolution & dedupe

Normalization + fuzzy matching

Event fingerprinting and merge

Enrichment (free only)

Company website discovery

Careers page role counts (best effort)

Output layer

CSV writers (deal_events.csv, company_profiles.csv, recruiter_briefs.csv)

Run report (JSON + log summary)

Storage model (simple but robust)

Use a lightweight local store:

data/raw/ (raw HTML/text snapshots)

data/processed/ (extracted articles, events, companies)

data/state/ (seen URLs + hashes + last_run metadata)

optional: SQLite for indexing (very helpful for dedupe + state)

Repo structure best practice
/config
  sources.yaml
  rules.yaml
/src
  /ingest
    rss_ingestor.py
    html_ingestor.py
    fetch.py
  /extract
    classify.py
    extract_event.py
    extract_company.py
    schemas.py
    validate.py
  /dedupe
    normalize.py
    match.py
    merge.py
  /enrich
    website.py
    careers.py
  /output
    csv_writer.py
    run_report.py
  /utils
    logging.py
    retry.py
    text.py
/tests
  test_ingest_rss.py
  test_extract_schema.py
  test_dedupe.py
  test_csv_output.py
main.py

Source ingestion best practices
RSS ingestion

Prefer RSS whenever possible (stable + low noise).

Maintain a seen_items store keyed by (source_name, item_guid|link).

Rules:

Fetch with conditional GET (If-Modified-Since, ETag) when available.

Normalize item URLs (strip tracking params: utm_*, fbclid, etc.).

HTML ingestion

Use:

canonical URL if present (<link rel="canonical">)

readability extraction (e.g., trafilatura/readability-lxml equivalent)

Strip nav/footer/related links; keep title, date, main content.

Crawl etiquette:

Rate limit per domain (e.g., 1 req/sec) + jitter.

Retry 429/5xx with exponential backoff.

Cache responses (by URL hash) for at least a day.

Anti-paywall rule

If a page is paywalled / blocked:

capture the failure reason

mark source as “degraded”

move on (don’t hack around it)

Extraction best practices (LLM + strict validation)
Use “extract to JSON schema” pattern

Provide the schema and require exact JSON.

Run a validator.

If invalid, run an automatic “repair” prompt once.

If still invalid, store as “failed extraction” with diagnostics.

Evidence snippets

For each extracted critical field (amount, round, investors, date):

store a short quote/snippet that contains the value.

this makes downstream trust + human QA easy.

Confidence scoring (practical implementation)

Start simple and deterministic:

Base: 0.4

+0.2 if amount present

+0.2 if round_type present

+0.1 if lead investor present

+0.1 if corroborated by 2+ sources

cap at 1.0

if contradictions found: -0.2

This keeps scoring explainable and consistent.

Normalization & dedupe best practices
Normalize entities

Company name normalization:

lowercase

remove punctuation, “Inc”, “Ltd”, “Limited”, “GmbH”

collapse whitespace

Investor normalization similarly (“Sequoia Capital” vs “Sequoia”)

Event fingerprint

Use a stable fingerprint for merging:

normalized_company_name

round_type (or “unknown”)

amount_bucket (exact if known; else “unknown”)

announced_date_window (date truncated to week)

Merge rules

Preserve all source_urls.

Prefer fields from higher-confidence extractions.

Keep an audit trail of merged candidates.

Enrichment best practices (free only)
Website discovery

From article (often includes domain)

Else from a simple heuristic (company name search is web-based; you can avoid for now and keep optional)

If uncertain, leave blank—don’t hallucinate

Careers page

If website known, try common paths: /careers, /jobs, /company/careers

Extract role counts by keyword buckets:

Sales, Marketing, Customer Success, RevOps, Partnerships

If blocked or dynamic-heavy, skip gracefully.

Output (CSV) best practices

Stable column order exactly as PRD schema

Lists serialized consistently:

lead_investors as ; separated values

source_urls as ; separated values

Always write headers even if empty output

Sort rows deterministically

Escape newlines in text fields (briefs) or replace with spaces

Logging & run reporting
Logs

Structured logs (JSON lines) with:

run_id

source

url

stage (ingest/extract/dedupe/output)

status (ok/fail)

error_type

Run report artifact

Write run_report.json each run:

start/end time

sources processed

counts:

fetched_articles

extracted_events

deduped_events

failed_extractions

top failure reasons

This is essential when the system runs unattended.

Testing best practices (Codex should implement early)
Unit tests

URL canonicalization / tracking param stripping

schema validation passes/fails

dedupe merges correctly

CSV writer deterministic output

Contract tests for sources

For each source:

store 1–2 “golden” HTML/RSS fixtures in /tests/fixtures/

test that:

main text extraction produces non-empty content

title/date parsing works

End-to-end test

Given fixture inputs:

run pipeline

assert:

correct number of events

correct dedupe

CSV headers match

stable output ordering

Operational best practices

Make runs idempotent: maintain state/seen_urls.json (or SQLite table).

Add a “dry run” mode to debug without writing outputs.

Include a “backfill” mode with date ranges (optional).

Version the schema (e.g., schema_version=1) inside CSV or run report for future changes.

Security & compliance best practices

Never store secrets in code. Use env vars.

Never attempt to bypass paywalls or access gated APIs.

Respect robots/crawl rate limits.