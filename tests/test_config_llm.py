from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from personal_scheduler.config import ConfigError, LLMSettings, load_llm_settings
from personal_scheduler.llm import GeminiCompatibleClient, OpenAICompatibleClient


class FakeTransport:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.calls: list[tuple[str, dict[str, str], dict, int]] = []

    def post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict,
        timeout_seconds: int,
    ) -> dict:
        self.calls.append((url, headers, payload, timeout_seconds))
        return self.response


class ConfigAndLlmTests(unittest.TestCase):
    def test_load_openai_settings(self) -> None:
        config = """
llm:
  provider: "openai"
  model: "gpt-4.1-mini"
  timeout_seconds: 45
  openai:
    base_url: "https://api.openai.com/v1"
    api_key: "sk-openai"
  gemini:
    base_url: "https://generativelanguage.googleapis.com/v1beta"
    api_key: "sk-gemini"
"""
        settings = load_llm_settings(config)
        self.assertEqual("openai", settings.provider)
        self.assertEqual("gpt-4.1-mini", settings.model)
        self.assertEqual(45, settings.timeout_seconds)
        self.assertEqual("https://api.openai.com/v1", settings.base_url)
        self.assertEqual("sk-openai", settings.api_key)

    def test_load_gemini_settings(self) -> None:
        config = """
llm:
  provider: "gemini"
  model: "gemini-2.5-flash"
  timeout_seconds: 30
  openai:
    base_url: "https://api.openai.com/v1"
    api_key: "sk-openai"
  gemini:
    base_url: "https://generativelanguage.googleapis.com/v1beta"
    api_key: "sk-gemini"
"""
        settings = load_llm_settings(config)
        self.assertEqual("gemini", settings.provider)
        self.assertEqual("gemini-2.5-flash", settings.model)
        self.assertEqual("https://generativelanguage.googleapis.com/v1beta", settings.base_url)
        self.assertEqual("sk-gemini", settings.api_key)

    def test_invalid_provider_raises(self) -> None:
        config = """
llm:
  provider: "unknown"
  model: "x"
  openai:
    base_url: "https://api.openai.com/v1"
    api_key: "k"
"""
        with self.assertRaises(ConfigError):
            load_llm_settings(config)

    def test_openai_client_request_and_response_shape(self) -> None:
        settings = LLMSettings(
            provider="openai",
            model="gpt-4.1-mini",
            timeout_seconds=60,
            base_url="https://api.openai.com/v1",
            api_key="sk-key",
        )
        transport = FakeTransport(
            response={"choices": [{"message": {"content": "ok-from-openai"}}]}
        )
        client = OpenAICompatibleClient(settings=settings, transport=transport)

        text = client.generate(system_prompt="sys", user_prompt="usr")

        self.assertEqual("ok-from-openai", text)
        self.assertEqual(1, len(transport.calls))
        url, headers, payload, timeout = transport.calls[0]
        self.assertEqual("https://api.openai.com/v1/chat/completions", url)
        self.assertEqual("Bearer sk-key", headers["Authorization"])
        self.assertEqual("gpt-4.1-mini", payload["model"])
        self.assertEqual("system", payload["messages"][0]["role"])
        self.assertEqual("user", payload["messages"][1]["role"])
        self.assertEqual(60, timeout)

    def test_gemini_client_request_and_response_shape(self) -> None:
        settings = LLMSettings(
            provider="gemini",
            model="gemini-2.5-flash",
            timeout_seconds=35,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="gm-key",
        )
        transport = FakeTransport(
            response={"candidates": [{"content": {"parts": [{"text": "ok-gemini"}]}}]}
        )
        client = GeminiCompatibleClient(settings=settings, transport=transport)

        text = client.generate(system_prompt="sys", user_prompt="usr")

        self.assertEqual("ok-gemini", text)
        self.assertEqual(1, len(transport.calls))
        url, headers, payload, timeout = transport.calls[0]
        self.assertIn("/models/gemini-2.5-flash:generateContent?key=gm-key", url)
        self.assertEqual("application/json", headers["Content-Type"])
        self.assertEqual("sys", payload["systemInstruction"]["parts"][0]["text"])
        self.assertEqual("usr", payload["contents"][0]["parts"][0]["text"])
        self.assertEqual(35, timeout)


if __name__ == "__main__":
    unittest.main()

