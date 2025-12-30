from __future__ import annotations

import json
import time
import random
from anthropic import Anthropic, RateLimitError, APIError

from dealscout.llm.schema import ArticleForLLM, LLMDealDecision
from dealscout.utils.logging import get_logger

logger = get_logger("claude_provider")


class ClaudeProvider:
    """
    Claude (Anthropic) provider with built-in retry logic and rate limiting.

    This provider uses the official Anthropic SDK to call Claude's API,
    with automatic retry handling for rate limits and transient errors.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 800,
        temperature: float = 0.0,
        max_retries: int = 5,
        initial_retry_delay: float = 1.0,
    ) -> None:
        """
        Initialize the Claude provider.

        Args:
            api_key: Anthropic API key
            model: Claude model to use (default: claude-sonnet-4-20250514)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0 = deterministic)
            max_retries: Maximum number of retry attempts
            initial_retry_delay: Initial delay for exponential backoff
        """
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.initial_retry_delay = initial_retry_delay

    def classify_and_extract(self, prompt: str, article: ArticleForLLM) -> LLMDealDecision:
        """
        Classify and extract deal information from an article using Claude.

        Args:
            prompt: The system prompt with instructions
            article: The article to analyze

        Returns:
            LLMDealDecision with extracted information

        Raises:
            Exception: If all retries are exhausted
        """
        last_exception = None

        for attempt in range(self.max_retries):
            try:
                # Call Claude API
                message = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    system="Return JSON only. You are analyzing articles to extract funding deal information.",
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                # Extract the text content from the response
                content = message.content[0].text

                # Parse and validate the JSON response
                return LLMDealDecision.model_validate_json(content)

            except RateLimitError as exc:
                # Handle rate limiting with exponential backoff
                last_exception = exc

                # Calculate delay with exponential backoff and jitter
                delay = self.initial_retry_delay * (2 ** attempt)
                jitter = random.uniform(0, 0.5 * delay)
                delay = delay + jitter

                logger.warning("rate_limit_hit", {
                    "attempt": attempt + 1,
                    "max_retries": self.max_retries,
                    "delay_seconds": delay,
                    "url": article.url,
                })

                if attempt < self.max_retries - 1:
                    time.sleep(delay)
                    continue
                else:
                    logger.error("rate_limit_exhausted", {
                        "url": article.url,
                        "max_retries": self.max_retries,
                    })
                    raise

            except APIError as exc:
                # Handle other API errors (500s, timeouts, etc.)
                last_exception = exc

                logger.warning("api_error", {
                    "attempt": attempt + 1,
                    "max_retries": self.max_retries,
                    "error": str(exc),
                    "url": article.url,
                })

                if attempt < self.max_retries - 1:
                    delay = self.initial_retry_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                else:
                    logger.error("api_error_exhausted", {
                        "url": article.url,
                        "error": str(exc),
                    })
                    raise

            except json.JSONDecodeError as exc:
                # JSON parsing error - don't retry
                logger.error("json_parse_error", {
                    "url": article.url,
                    "error": str(exc),
                    "content": content if 'content' in locals() else None,
                })
                raise

            except Exception as exc:
                # Unexpected error
                last_exception = exc
                logger.error("claude_request_failed", {
                    "attempt": attempt + 1,
                    "error": str(exc),
                    "url": article.url,
                })

                if attempt < self.max_retries - 1:
                    delay = self.initial_retry_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                raise

        # If we exhausted all retries
        if last_exception:
            raise last_exception
        raise RuntimeError("Failed to process article after all retries")
