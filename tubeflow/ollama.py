from __future__ import annotations

import json
import time
from typing import Any

import httpx


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, base_url: str = "http://127.0.0.1:11434", model: str = "qwen2.5:1.5b-instruct", timeout: float = 180.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def diagnostics(self) -> dict[str, Any]:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            models = response.json().get("models", [])
            return {"reachable": True, "models": [item.get("name", "") for item in models]}
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            return {"reachable": False, "models": [], "error": str(exc)}

    def generate_json(self, system: str, prompt: str, retries: int = 1, format_schema: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "stream": False,
            "format": format_schema or "json",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "options": {"temperature": 0.35, "top_p": 0.9},
        }
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            try:
                response = httpx.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                content = response.json()["message"]["content"]
                result = json.loads(content)
                if not isinstance(result, dict):
                    raise OllamaError("The model returned JSON that is not an object.")
                return result
            except (httpx.HTTPError, json.JSONDecodeError, KeyError, OllamaError) as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(1 + attempt)
        raise OllamaError(f"Ollama generation failed after {retries + 1} attempts: {last_error}")
