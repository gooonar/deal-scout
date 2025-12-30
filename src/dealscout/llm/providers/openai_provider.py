from __future__ import annotations

import time
import random
import httpx

from dealscout.llm.schema import ArticleForLLM, LLMDealDecision
from dealscout.utils.logging import get_logger

logger = get_logger("openai_provider")


class OpenAIProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        max_tokens: int,
        temperature: float,
        max_retries: int = 5,
        initial_retry_delay: float = 1.0,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.initial_retry_delay = initial_retry_delay

    def classify_and_extract(self, prompt: str, article: ArticleForLLM) -> LLMDealDecision:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": "Return JSON only."},
                {"role": "user", "content": prompt},
            ],
        }

        last_exception = None
        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=30.0) as client:
                    resp = client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers=headers,
                        json=payload
                    )

                    # If successful, return result
                    if resp.status_code == 200:
                        data = resp.json()
                        content = data["choices"][0]["message"]["content"]
                        return LLMDealDecision.model_validate_json(content)

                    # Handle rate limiting with exponential backoff
                    if resp.status_code == 429:
                        retry_after = resp.headers.get("retry-after")
                        if retry_after:
                            delay = float(retry_after)
                        else:
                            # Exponential backoff with jitter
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

                    # For other errors, raise immediately
                    resp.raise_for_status()

            except httpx.HTTPStatusError as exc:
                last_exception = exc
                if exc.response.status_code == 429 and attempt < self.max_retries - 1:
                    # Already handled above, but just in case
                    continue
                raise
            except Exception as exc:
                last_exception = exc
                logger.error("openai_request_failed", {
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
