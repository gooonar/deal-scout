from __future__ import annotations

from dealscout.llm.schema import ArticleForLLM, LLMDealDecision


class GeminiProvider:
    def __init__(self, api_key: str, model: str, max_tokens: int, temperature: float) -> None:
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    def classify_and_extract(self, prompt: str, article: ArticleForLLM) -> LLMDealDecision:
        raise RuntimeError("Gemini provider not implemented yet.")
