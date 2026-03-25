from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

from personal_scheduler.llm import LLMClient


class ConstraintRefiner(Protocol):
    def refine(self, global_constraints: str, today_note: str, day: date) -> str:
        ...


class SchedulePlanner(Protocol):
    def plan(self, refined_constraints: str, recent_plans: list[str], day: date) -> str:
        ...


def _day_context(day: date) -> str:
    weekday_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return f"{day.isoformat()} ({weekday_names[day.weekday()]})"


@dataclass
class LLMConstraintRefiner:
    client: LLMClient

    def refine(self, global_constraints: str, today_note: str, day: date) -> str:
        system_prompt = (
            "你是约束条件整理 Agent。你的任务是把用户的全局约束和今日个性化需求，"
            "整理成结构化、可执行的“今日约束条件”。输出使用 Markdown。"
        )
        user_prompt = (
            "请整理今日约束条件。\n\n"
            f"【当前完整日期信息】\n{_day_context(day)}\n\n"
            f"【全局约束】\n{global_constraints}\n\n"
            f"【今日需求】\n{today_note or '（无特殊要求）'}\n\n"
            "请输出：\n"
            "1) 今日重点倾向\n2) 必须遵守时间段\n3) 外部可用时间限制\n4) 可调整弹性建议"
        )
        return self.client.generate(system_prompt=system_prompt, user_prompt=user_prompt)


@dataclass
class LLMSchedulePlanner:
    client: LLMClient

    def plan(self, refined_constraints: str, recent_plans: list[str], day: date) -> str:
        recent = "\n\n---\n\n".join(recent_plans) if recent_plans else "（无历史规划）"
        system_prompt = (
            "你是日程规划 Agent。请基于今日约束和过去三天规划，"
            "生成一份今天的 Markdown 日程，且必须包含 mermaid gantt 代码块。"
        )
        user_prompt = (
            f"目标完整日期：{_day_context(day)}\n\n"
            f"【今日约束条件】\n{refined_constraints}\n\n"
            f"【过去三天规划】\n{recent}\n\n"
            "输出要求：\n"
            "- 首段是标题\n"
            "- 包含 mermaid gantt 代码块\n"
            "- 包含简短的规划说明与备注"
        )
        return self.client.generate(system_prompt=system_prompt, user_prompt=user_prompt)


@dataclass
class HeuristicConstraintRefiner:
    def refine(self, global_constraints: str, today_note: str, day: date) -> str:
        note = today_note.strip() if today_note.strip() else "（无特殊要求）"
        return (
            "# 今日约束整理\n\n"
            f"## 日期\n{_day_context(day)}\n\n"
            "## 来自全局约束\n"
            f"{global_constraints.strip()}\n\n"
            "## 今日特殊要求\n"
            f"{note}\n"
        )


@dataclass
class HeuristicSchedulePlanner:
    def plan(self, refined_constraints: str, recent_plans: list[str], day: date) -> str:
        recent_count = len(recent_plans)
        exercise_hint = ""
        if recent_count > 0 and all("运动" not in content for content in recent_plans):
            exercise_hint = "\n- 过去三天未出现“运动”关键词，建议今天增加轻量运动时段。"

        return f"""# {day.isoformat()} 日程规划

```mermaid
gantt
    title Today Plan
    dateFormat  HH:mm
    axisFormat  %H:%M
    section Morning
    Morning routine :done, m1, 08:00, 01:00
    section Day
    Focus block     :active, d1, 10:00, 03:00
    section Night
    Relax           :n1, 20:00, 01:30
```

## 今日约束依据
{refined_constraints}

## 规划备注
- 本计划由两阶段流程生成：约束整理 -> 日程规划。
- 已读取最近 {recent_count} 天历史计划。{exercise_hint}
"""

