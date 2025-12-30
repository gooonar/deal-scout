from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from dealscout.llm.subagent_processor import SubagentProcessor
from dealscout.llm.schema import ArticleForLLM, LLMDealDecision
from dealscout.llm.settings import LLMSettings
from dealscout.utils.logging import get_logger

logger = get_logger("agent_processor")


class AgentProcessor:
    """
    Agent-based processor that delegates to SubagentProcessor.

    This is a compatibility layer that uses the new SubagentProcessor
    which leverages Claude Code's Agent SDK.
    """

    def __init__(
        self,
        settings: LLMSettings,
        num_agents: int = 3,
        rate_limit_per_minute: int = 50,
    ) -> None:
        """
        Initialize the agent processor.

        Args:
            settings: LLM settings
            num_agents: Number of parallel agents to use (default: 3)
            rate_limit_per_minute: Not used with subagents (kept for compatibility)
        """
        self.processor = SubagentProcessor(num_agents=num_agents)
        logger.info("agent_processor_initialized", {
            "num_agents": num_agents,
            "using_subagents": True,
        })

    def process_batch(
        self,
        articles: list[ArticleForLLM],
        fail_fast: bool = False,
    ) -> dict[str, dict[str, Any]]:
        """
        Process a batch of articles using Claude Code subagents.

        Args:
            articles: List of articles to process
            fail_fast: If True, stop processing on first error

        Returns:
            Dictionary mapping article URLs to results
        """
        return self.processor.process_batch(articles, fail_fast=fail_fast)
