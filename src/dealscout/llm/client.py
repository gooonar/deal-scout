from __future__ import annotations

from dealscout.llm.schema import ArticleForLLM, LLMDealDecision
from dealscout.llm.settings import LLMSettings
from dealscout.llm.subagent_processor import SubagentProcessor


class LLMClient:
    """
    LLM client that uses Claude Code subagents for processing.

    This client spawns Claude Code subagents to handle LLM processing,
    avoiding API rate limits and providing better parallelization.
    """

    def __init__(self, settings: LLMSettings) -> None:
        """
        Initialize the LLM client with subagent processor.

        Args:
            settings: LLM settings (currently just uses num_agents)
        """
        self.processor = SubagentProcessor(num_agents=settings.num_agents)

    def classify_and_extract(self, article: ArticleForLLM) -> LLMDealDecision:
        """
        Classify and extract deal information from an article.

        Uses a Claude Code subagent to analyze the article.

        Args:
            article: The article to analyze

        Returns:
            LLMDealDecision with extracted information

        Raises:
            Exception: If processing fails
        """
        result = self.processor.process_article(article)

        if not result["success"]:
            raise RuntimeError(f"Failed to process article: {result['error']}")

        return result["decision"]
