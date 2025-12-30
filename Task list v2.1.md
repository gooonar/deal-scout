src/dealscout/ingest/html_ingestor.py

Instructions
Implement:

canonicalize_url(url): strip utm_*, fbclid, gclid, trailing slashes where safe

url_allowed(url, source_rules): domain allowlist + allow/deny prefixes/regex

Acceptance tests

https://x.com/a?utm_source=y&fbclid=123 → canonical strips params

A denied path is rejected even if domain matches

Ticket 3 — HTML “candidate link extraction” tightened + source-scoped

Goal: Stop harvesting nav links and category pages.

Files

src/dealscout/ingest/html_ingestor.py

Instructions

Only collect links that:

are same-domain (or allowed domains in config)

pass url_allowed

are not repeated

do not look like category/list pages (e.g. contain /tag/, /category/ unless explicitly allowed)

Limit candidate URLs: max_links_per_run per source.

Prefer links that look like articles:

contain /YYYY/MM/DD/ OR

have a slug length threshold OR

match an allow regex

Acceptance tests

From a fixture HTML page containing 100 links, only the top N candidates are returned

Links to /privacy, /about, /guides are excluded

Ticket 4 — Article “sanity gate” before deal detection

Goal: Reject junk pages even if they slipped through URL filtering.

Files

src/dealscout/extract/sanity.py (new)

Called from pipeline before detect.py

Rules
Reject page if any:

extracted main text < min_text_chars (per source, default 1000)

title is “About”, “Legal”, “Privacy”, “Home”, “Guides” (configurable deny list)

extracted text is dominated by boilerplate (optional simple heuristic: repeated nav words)

Acceptance tests

A “Legal” page fixture is rejected

A short stub page (<1000 chars) is rejected

A real article fixture passes

Ticket 5 — Improve deal detection to avoid advice/meta articles

Goal: Avoid “How to raise a Series A” style false positives.

Files

src/dealscout/extract/detect.py

Instructions

Add a two-stage detector:

Stage A: must contain at least one “deal anchor” term (raised/led by/acquired/financing/round)

Stage B: must contain at least one “company signal”:

proper noun patterns near anchor OR

common funding phrasing: “X raised…”, “X secured…”, “X closed…”

Add a denylist for meta/advice:

“how to”, “tips”, “guide”, “what to know”, “remember while raising”, “investors share”

If denylist hit AND no amount/round/company pattern present → is_deal = False

Acceptance tests

Advice article fixture → False

Funding announcement fixture → True

Ticket 6 — Add a “source noise report” to run_report.json

Goal: Make it obvious which sources are polluting output.

Files

src/dealscout/output/run_report.py

Instructions
Add per-source stats:

links found

candidates fetched

rejected_by_url_rules

rejected_by_sanity

deals_detected

deals_extracted

failures

Acceptance tests

run_report includes per-source breakdown keys

totals equal sum of per-source metrics

V2.1 Definition of Done

No “Legal/About/Disclaimer/Guides” rows appear in deal_events.csv

BusinessInsider either:

disabled OR

produces only Startup pages (no Guides/Home/Style)

% of rows that are genuine deal events rises substantially (you’ll see it immediately)

V2.2 — Completeness Next (better company names, investors, enrichment)
Ticket 7 — Improve company name extraction (title parsing rules)

Goal: company_name becomes a real company name, not the full headline.

Files

src/dealscout/extract/parse_event.py

Instructions
Implement ordered title patterns:

^(COMPANY) (raises|raised|secures|lands|closes|bags|announces)

^(COMPANY)[:–—-] (company before colon/dash)

(ACQUIRER) acquires (TARGET) → set company_name = TARGET and add optional acquirer field (store in notes if schema unchanged)

If none match, fallback to first proper-noun phrase near first deal anchor in body

Acceptance tests

“Acme raises $10M…” → company_name = Acme

“Acme: …” → Acme

“BigCo acquires SmallCo” → SmallCo

Ticket 8 — Investors extraction improvements (led by + participation)

Goal: Fill lead_investors more often than V1.

Files

src/dealscout/extract/parse_event.py

src/dealscout/extract/patterns.py (new, keep regexes tidy)

Instructions
Add patterns:

led by (INVESTOR LIST)

co-led by

with participation from

joined by
Implement robust list splitting:

split on commas + “and”

strip trailing clauses (“alongside…”, “including…”)

Acceptance tests

“led by Sequoia and a16z” extracts both, lead includes Sequoia

“participation from X, Y” adds to other investors

Ticket 9 — Round + amount parsing upgrades (currency + shorthand)

Goal: Better parsing for $25M, £3.2m, €10 million.

Files

src/dealscout/extract/patterns.py

src/dealscout/extract/parse_event.py

Instructions

Normalize shorthand:

k, m, bn to numeric

Support symbols + words:

$, £, €

“million”, “billion”

If “undisclosed” near amount phrase → amount = Undisclosed

Acceptance tests

$25M → 25000000 USD

£3.2m → 3200000 GBP

€10 million → 10000000 EUR

“undisclosed” → value null, label “Undisclosed”

Ticket 10 — Lightweight enrichment: website + product summary (free-only)

Goal: Stop company_profiles.csv being empty.

Files

src/dealscout/enrich/website.py

src/dealscout/enrich/product_summary.py

integrate into pipeline after extraction/dedupe

Website strategy (best-effort, non-hallucinating)

If article contains a clear domain-like string near company mention → use it

Else look for outbound links on the page that are not the publisher domain:

prefer those whose anchor text contains company name

If uncertain → leave blank

Product summary strategy

Rule-based first:

find sentence containing “builds/provides/offers/platform/software/helps”

return 1–2 sentences max
If none → blank

Acceptance tests

Fixture article containing company link produces website

Product summary is non-empty for an article with “provides a platform…”

Ticket 11 — QA report command (so you can measure improvements)

Goal: A quick diagnostic you can run after each change.

Files

src/dealscout/cli.py

src/dealscout/qa/report.py (new)

Command

python -m dealscout qa --in data/out/latest

Outputs

missingness by field (percent empty)

top 20 lowest-confidence events

sample 10 random events

duplicates found/merged count

per-source noise rate

Acceptance tests

QA command runs with no errors and prints a readable report

Ticket 12 — Add regression fixtures from your V1 failures

Goal: Ensure “Legal/About/Guides” never come back.

Files

tests/fixtures/html/ add 3–5 pages that caused V1 noise (or simplified HTML snapshots)

tests/test_filters.py, tests/test_sanity.py

Acceptance tests

Those fixtures are rejected by URL rules or sanity gate

V2.2 Definition of Done (measurable)

Target improvements vs V1:

company_profiles.csv has non-empty product_summary in >50% of rows

deal_events.csv:

round_type missing < 25%

lead_investors missing < 50%

company_name looks like a company (not full headline) in >80%

QA report shows major drop in rejected non-articles