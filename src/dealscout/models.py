from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class Article(BaseModel):
    article_id: str = Field(default_factory=lambda: str(uuid4()))
    source_name: str
    url: str
    title: str
    published_at: datetime | None = None
    fetched_at: datetime
    summary: str | None = None
    text_path: str | None = None


class DealEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    company_name: str
    company_website: str | None = None
    event_type: Literal["funding_round", "acquisition", "merger", "strategic_investment"]
    round_type: str | None = None
    amount: str | None = None
    currency: str | None = None
    announced_date: date
    lead_investors: list[str] = Field(default_factory=list)
    other_investors: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
    evidence_snippets: list[str] = Field(default_factory=list)
    source_evidence: list[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0)


class CompanyProfile(BaseModel):
    company_name: str
    website: str | None = None
    hq_country: str | None = None
    employee_size_band: str | None = None
    company_type: str
    customer_type: str
    gtm_motion: str
    product_summary: str | None = None


class RecruiterBrief(BaseModel):
    company_name: str
    event_summary: str
    why_it_matters: list[str]
    likely_roles_next_90_days: list[str]
    recommended_next_actions: list[str]
    confidence_score: float = Field(ge=0.0, le=1.0)
