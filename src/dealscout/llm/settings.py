from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class LLMSettings:
    """Settings for LLM processing (currently using Claude Code subagents)."""
    use_subagents: bool = True
    num_agents: int = 3
    # Legacy fields for backward compatibility
    provider: str = "subagent"
    model: str = "claude-sonnet-4"
    api_key: str | None = None
    max_tokens: int = 800
    temperature: float = 0.0


def load_settings() -> LLMSettings:
    """
    Load LLM settings from environment variables.

    Note: This system now uses Claude Code subagents by default,
    so no API key is required. The system spawns subagents that
    use Claude Code's built-in capabilities.

    Environment Variables:
        DEALSCOUT_USE_SUBAGENTS: Use Claude Code subagents (default: true)
        DEALSCOUT_NUM_AGENTS: Number of parallel subagents (default: 3)
    """
    return LLMSettings(
        use_subagents=os.getenv("DEALSCOUT_USE_SUBAGENTS", "true").lower() == "true",
        num_agents=int(os.getenv("DEALSCOUT_NUM_AGENTS", "3")),
    )
