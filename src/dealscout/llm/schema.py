from __future__ import annotations

from pydantic import BaseModel

from dealscout.models import DealEvent


class ArticleForLLM(BaseModel):
    url: str
    title: str
    text: str


class LLMDealDecision(BaseModel):
    is_deal: bool
    reason_if_false: str | None = None
    event: DealEvent | None = None
