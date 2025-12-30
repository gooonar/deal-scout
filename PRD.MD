Product Requirements Document (PRD)
Product Name

DealScout (Working Name)
Automated funding & deal intelligence agent for GTM recruitment

1. Purpose & Goals
Problem

GTM recruiters need early, reliable signals that a company is about to hire commercial leadership and teams. Funding announcements are one of the strongest signals, but they are:

scattered across many sources,

inconsistently formatted,

often duplicated,

lacking GTM context.

Goal

Build an automated agent that:

Continuously scans free, public data sources

Identifies funding and deal events

Extracts and normalizes key details

Classifies companies for GTM hiring relevance

Outputs clean, deduplicated CSV files for recruiter workflows

2. Non-Goals (Explicit)

The system will not:

Use any paid APIs or subscriptions

Guarantee absolute financial accuracy (confidence scoring instead)

Replace human judgment in outreach

Scrape sites that explicitly disallow automated access

3. Users
Primary users

GTM recruiters

Research associates

Talent intelligence / BD teams

Secondary users

Leadership (weekly summaries)

Ops teams (CRM ingestion)

4. Data Sources (Free Only)
Tier 1 – RSS / Structured (Preferred)

These must be implemented first.

Source	Type	Notes
VC News Daily	RSS	Clean, funding-focused
TechCrunch (Startups)	RSS / category feed	High signal, some noise
TechFundingNews	HTML + category pages	Funding-heavy
Sequoia Capital stories	HTML	Portfolio announcements
a16z blog	HTML	Investment announcements
Bessemer Venture Partners news	HTML	Portfolio funding
Y Combinator company directory	HTML	Enrichment (not funding timing)
Tier 2 – Press releases

Business Wire (free articles)

PR Newswire (free articles)

GlobeNewswire

Tier 3 – Company-owned signals

Company blog / newsroom

Careers pages (for enrichment only)

Constraint:
If a source introduces a paywall, CAPTCHA, or paid API requirement, it must be excluded.

5. Core User Stories
US-1: Discover new funding events

As a recruiter, I want new funding rounds automatically detected so I know which companies are likely to hire.

US-2: See GTM relevance

As a recruiter, I want funding events classified so I know which ones are worth calling on.

US-3: Avoid duplicates

As a researcher, I want the same round merged across sources so I don’t waste time.

US-4: Export clean data

As an ops user, I want CSV output that can be loaded into CRM or spreadsheets without manual cleanup.

6. Functional Requirements
6.1 Ingestion

System ingests data daily from configured sources

Supports:

RSS feeds

Public HTML pages

Stores raw text for traceability

6.2 Event Detection

The agent must identify whether an article describes:

Funding round

Acquisition

Merger

Strategic investment

Ignore:

Opinion pieces

Market analysis without a deal

Product launches without capital events

6.3 Data Extraction (DealEvent)

For each detected event, extract:

Field	Required	Notes
company_name	✅	Normalized
company_website	❌	Best-effort
event_type	✅	funding_round / acquisition / merger
announced_date	✅	ISO-8601
round_type	❌	Seed, Series A, etc
amount	❌	Numeric or “Undisclosed”
currency	❌	Default to USD if unclear
lead_investors	❌	List
other_investors	❌	List
source_urls	✅	One or more
evidence_snippets	✅	Quotes proving extraction
confidence_score	✅	0.0–1.0
6.4 Classification (GTM-focused)

Each event must be classified with:

Field	Values
company_type	B2B SaaS / B2C / Marketplace / Fintech / AI / Other
customer_type	SMB / Mid-Market / Enterprise / Mixed
gtm_motion	Sales-led / PLG / Hybrid / Unknown
hiring_likelihood	Low / Medium / High
6.5 Enrichment (Free only)

Best-effort enrichment using:

Company website

Careers page

Public LinkedIn job postings (no login scraping)

Fields:

hq_country

employee_size_estimate (banded)

open_roles_summary (counts by function)

product_summary (1–2 sentences)

6.6 Deduplication

Same event across multiple sources must be merged

Deduplication key:

normalized_company_name +
round_type +
announced_date ± 7 days


Preserve all source URLs

6.7 Output (CSV)

The system must produce:

1. deal_events.csv

One row per unique deal event

2. company_profiles.csv

One row per company snapshot

3. recruiter_briefs.csv

Human-readable summary fields

7. CSV Schemas
deal_events.csv
event_id
company_name
company_website
event_type
round_type
amount
currency
announced_date
lead_investors
other_investors
source_urls
confidence_score

company_profiles.csv
company_name
website
hq_country
employee_size_band
company_type
customer_type
gtm_motion
product_summary

recruiter_briefs.csv
company_name
event_summary
why_it_matters
likely_roles_next_90_days
recommended_next_actions
confidence_score

8. Quality & Confidence Rules

If amount OR round_type missing → confidence ≤ 0.6

If multiple independent sources agree → confidence ≥ 0.8

If only one low-quality source → confidence ≤ 0.5

Evidence snippets required for all critical fields

9. Non-Functional Requirements

Fully automated

Deterministic CSV output

Idempotent runs (same inputs → same outputs)

Configurable source list

Clear error logging for failed sources

Acceptance Tests
A. Ingestion

AT-1:
Given a valid RSS feed
When the agent runs
Then new articles are ingested and logged with timestamps

AT-2:
Given an HTML source
When the page contains a funding announcement
Then the main article text is extracted without navigation clutter

B. Detection

AT-3:
Given an article stating “Company X raised $25M in Series A”
Then a DealEvent is created with event_type = funding_round

AT-4:
Given an opinion article with no deal
Then no DealEvent is created

C. Extraction

AT-5:
Given “raised $25 million in a Series B led by Sequoia”
Then:

amount = 25000000

round_type = Series B

lead_investors includes “Sequoia”

AT-6:
Given “raised an undisclosed amount”
Then:

amount = Undisclosed

confidence_score ≤ 0.6

D. Deduplication

AT-7:
Given two articles from different sources about the same round
Then:

one DealEvent exists

both source URLs are preserved

E. Classification

AT-8:
Given a B2B SaaS company raising Series A
Then hiring_likelihood = High

AT-9:
Given a pre-seed consumer app
Then hiring_likelihood ≤ Medium

F. CSV Output

AT-10:
Given a completed run
Then all CSV files are generated with headers and valid rows

AT-11:
Given a rerun with no new data
Then CSV outputs are identical (no duplication)

G. Evidence & Confidence

AT-12:
Every DealEvent row must include at least one evidence_snippet

AT-13:
Confidence score must be present and between 0.0 and 1.0

10. Phase-2 (Explicitly Out of Scope for Now)

CRM integrations

Email or Slack alerts

Paid datasets

Social media scraping

Predictive hiring timelines