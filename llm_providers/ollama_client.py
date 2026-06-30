"""Groq API client for LLM inference (replaces Ollama)."""

import json
import logging
import re
from typing import Any

from groq import Groq

from app_config import settings

logger = logging.getLogger(__name__)


class GroqClient:
    """Client for interacting with Groq API."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.groq_api_key
        self.model = model or settings.groq_model
        self.timeout = settings.timeout_seconds
        self._client = Groq(api_key=self.api_key)

    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        **kwargs: Any,
    ) -> str:
        """Send a chat completion request to Groq."""
        model = model or self.model
        temperature = temperature if temperature is not None else settings.llm_temperature

        logger.debug(f"Sending chat request to Groq with model {model}")

        response = self._client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=4096,
        )

        content = response.choices[0].message.content or ""
        logger.debug(f"Received response: {len(content)} characters")
        return content

    def parse_json_response(self, response: str) -> dict | list:
        """Parse JSON from LLM response, handling markdown code blocks."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        if "```json" in response:
            start = response.find("```json") + 7
            end = response.find("```", start)
            return json.loads(response[start:end].strip())
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            return json.loads(response[start:end].strip())

        json_match = re.search(r'\{.*\}|\[.*\]', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())

        raise json.JSONDecodeError("Could not find valid JSON in response", response, 0)


# Global client instance — kept as `ollama_client` for backward compatibility
ollama_client = GroqClient()
