from __future__ import annotations

from dealscout.llm.schema import ArticleForLLM


def build_prompt(article: ArticleForLLM) -> str:
    return f"""
You are an extraction engine. Return JSON only (no markdown).

Task: Decide if the article describes a single discrete funding/acquisition/merger event.

Reject (is_deal=false) for:
- listicles (Top/Best/Guide/How to)
- advice/opinion/analysis pieces
- pages not describing a single event

If is_deal=true:
- Do not guess
- For any extracted amount/round/investor/date include evidence snippets quoted from the text
- If evidence is missing, set the field to null

Return JSON matching this schema:
{{
  "is_deal": true|false,
  "reason_if_false": "string or null",
  "event": {{
    "company_name": "string",
    "company_website": "string or null",
    "event_type": "funding_round|acquisition|merger|strategic_investment",
    "round_type": "string or null",
    "amount": "string or null",
    "currency": "string or null",
    "announced_date": "YYYY-MM-DD",
    "lead_investors": ["..."],
    "other_investors": ["..."],
    "source_urls": ["..."],
    "evidence_snippets": ["..."],
    "source_evidence": ["..."],
    "confidence_score": 0.0
  }}
}}

URL: {article.url}
Title: {article.title}
Text: {article.text}
""".strip()
