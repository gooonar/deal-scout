from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class SourceConfig(BaseModel):
    name: str
    type: Literal["rss", "html"]
    urls: list[str]
    enabled: bool = True
    rate_limit_per_domain_sec: float = Field(default=1.0, ge=0.0)
    allow_domains: list[str] = Field(default_factory=list)
    allow_prefixes: list[str] = Field(default_factory=list)
    deny_prefixes: list[str] = Field(default_factory=list)
    allow_regex: list[str] = Field(default_factory=list)
    deny_regex: list[str] = Field(default_factory=list)
    max_links_per_run: int = Field(default=20, ge=1)
    max_items_per_run: int = Field(default=50, ge=1)
    min_text_chars: int = Field(default=1200, ge=0)
    deny_titles: list[str] = Field(default_factory=list)


class SourcesConfig(BaseModel):
    sources: list[SourceConfig]


def load_sources(path: str | Path) -> list[SourceConfig]:
    path = Path(path)
    data = yaml.safe_load(path.read_text())
    cfg = SourcesConfig.model_validate(data)
    return cfg.sources
