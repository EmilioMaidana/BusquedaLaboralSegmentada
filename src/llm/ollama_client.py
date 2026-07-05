import json
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.core.ports import LLMClient


class OllamaClient(LLMClient):
    """LLMClient adapter for a local Ollama server (http://<host>:11434)."""

    def __init__(self, base_url: str, timeout: float = 180.0) -> None:
        self._client = httpx.Client(base_url=base_url, timeout=timeout)

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    def _chat(self, *, system: str, prompt: str, model: str, json_format: bool) -> str:
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
        }
        if json_format:
            payload["format"] = "json"
        response = self._client.post("/api/chat", json=payload)
        response.raise_for_status()
        return response.json()["message"]["content"]

    def complete_json(self, *, system: str, prompt: str, model: str) -> dict[str, Any]:
        content = self._chat(system=system, prompt=prompt, model=model, json_format=True)
        return json.loads(content)

    def complete_text(self, *, system: str, prompt: str, model: str) -> str:
        return self._chat(system=system, prompt=prompt, model=model, json_format=False)
