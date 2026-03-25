from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from personal_scheduler.agents import LLMConstraintRefiner, LLMSchedulePlanner
from personal_scheduler.llm import LLMClient


@dataclass
class FakeLlmClient(LLMClient):
    response: str = "ok"

    def __post_init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.response


class AgentPromptTests(unittest.TestCase):
    def test_constraint_refiner_injects_full_date(self) -> None:
        client = FakeLlmClient(response="constraint-result")
        refiner = LLMConstraintRefiner(client=client)

        result = refiner.refine("constraints", "today note", date(2026, 3, 25))

        self.assertEqual("constraint-result", result)
        self.assertEqual(1, len(client.calls))
        _, user_prompt = client.calls[0]
        self.assertIn("【当前完整日期信息】", user_prompt)
        self.assertIn("2026-03-25 (Wednesday)", user_prompt)

    def test_schedule_planner_injects_full_date(self) -> None:
        client = FakeLlmClient(response="plan-result")
        planner = LLMSchedulePlanner(client=client)

        result = planner.plan("refined", ["h1", "h2"], date(2026, 3, 25))

        self.assertEqual("plan-result", result)
        self.assertEqual(1, len(client.calls))
        _, user_prompt = client.calls[0]
        self.assertIn("目标完整日期：2026-03-25 (Wednesday)", user_prompt)


if __name__ == "__main__":
    unittest.main()

