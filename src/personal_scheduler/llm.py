from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol
from urllib import request

from personal_scheduler.config import LLMSettings


class LLMError(RuntimeError):
    """Raised when LLM request or response is invalid."""


class LLMClient(Protocol):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        ...


class HttpTransport(Protocol):
    def post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        ...


class UrlLibTransport(HttpTransport):
    def post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(url=url, data=body, method="POST")
        for key, value in headers.items():
            req.add_header(key, value)
        with request.urlopen(req, timeout=timeout_seconds) as resp:  # noqa: S310
            raw = resp.read().decode("utf-8")
            return json.loads(raw)


@dataclass
class OpenAICompatibleClient(LLMClient):
    settings: LLMSettings
    transport: HttpTransport

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self.settings.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        response = self.transport.post_json(
            url=url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.settings.api_key}",
            },
            payload=payload,
            timeout_seconds=self.settings.timeout_seconds,
        )
        return _extract_openai_text(response)


@dataclass
class GeminiCompatibleClient(LLMClient):
    settings: LLMSettings
    transport: HttpTransport

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        url = (
            f"{self.settings.base_url.rstrip('/')}/models/"
            f"{self.settings.model}:generateContent?key={self.settings.api_key}"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        response = self.transport.post_json(
            url=url,
            headers={"Content-Type": "application/json"},
            payload=payload,
            timeout_seconds=self.settings.timeout_seconds,
        )
        return _extract_gemini_text(response)


def build_llm_client(settings: LLMSettings, transport: HttpTransport | None = None) -> LLMClient:
    actual_transport = transport or UrlLibTransport()
    if settings.provider == "openai":
        return OpenAICompatibleClient(settings=settings, transport=actual_transport)
    if settings.provider == "gemini":
        return GeminiCompatibleClient(settings=settings, transport=actual_transport)
    raise LLMError(f"Unsupported provider: {settings.provider}")


def _extract_openai_text(response: dict[str, Any]) -> str:
    try:
        choices = response["choices"]
        message = choices[0]["message"]
        content = message["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("OpenAI 响应结构无效。") from exc

    if isinstance(content, str):
        text = content.strip()
    elif isinstance(content, list):
        chunks = [item.get("text", "") for item in content if isinstance(item, dict)]
        text = "".join(chunks).strip()
    else:
        text = ""

    if not text:
        raise LLMError("OpenAI 响应内容为空。")
    return text


def _extract_gemini_text(response: dict[str, Any]) -> str:
    try:
        candidates = response["candidates"]
        parts = candidates[0]["content"]["parts"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("Gemini 响应结构无效。") from exc

    chunks = []
    for item in parts:
        if isinstance(item, dict):
            chunks.append(str(item.get("text", "")))
    text = "".join(chunks).strip()
    if not text:
        raise LLMError("Gemini 响应内容为空。")
    return text

