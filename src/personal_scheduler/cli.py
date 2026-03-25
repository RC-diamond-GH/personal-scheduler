from __future__ import annotations

import argparse
from pathlib import Path

from personal_scheduler.agents import (
    HeuristicConstraintRefiner,
    HeuristicSchedulePlanner,
    LLMConstraintRefiner,
    LLMSchedulePlanner,
)
from personal_scheduler.config import ConfigError, load_llm_settings
from personal_scheduler.infrastructure import (
    ConsoleIO,
    LocalFileStore,
    LocalHistoryStore,
    SubprocessEditor,
    SystemClock,
    VimLongTextInput,
)
from personal_scheduler.llm import LLMError, build_llm_client
from personal_scheduler.models import AppPaths
from personal_scheduler.services import (
    BootstrapService,
    ConfigService,
    HistoryService,
    InitializationWizard,
    PlanService,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="psched", description="Personal Scheduler CLI")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("plan", help="生成今日计划")
    sub.add_parser("config", help="编辑配置与约束")
    sub.add_parser("history", help="查看历史计划")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    command = args.command or "plan"

    io = ConsoleIO()
    files = LocalFileStore()
    editor = SubprocessEditor()
    paths = AppPaths(root=Path.home() / "psched")
    history = LocalHistoryStore(paths, files)
    clock = SystemClock()
    long_text_input = VimLongTextInput(editor, files)

    wizard = InitializationWizard(paths, io, files, editor)
    bootstrap = BootstrapService(paths, files, wizard)
    bootstrap.ensure_initialized()

    if command == "config":
        ConfigService(paths, io, editor).run()
        return
    if command == "history":
        HistoryService(io, history, editor).run()
        return

    constraint_refiner = HeuristicConstraintRefiner()
    schedule_planner = HeuristicSchedulePlanner()
    try:
        settings = load_llm_settings(files.read_text(paths.config_file))
        llm_client = build_llm_client(settings)
        constraint_refiner = LLMConstraintRefiner(client=llm_client)
        schedule_planner = LLMSchedulePlanner(client=llm_client)
    except (ConfigError, LLMError, OSError, ValueError) as exc:
        io.print(f"[系统提示] LLM 配置不可用，回退到本地启发式规划。原因: {exc}")

    PlanService(
        paths=paths,
        io=io,
        files=files,
        history=history,
        long_text_input=long_text_input,
        clock=clock,
        editor=editor,
        constraint_refiner=constraint_refiner,
        schedule_planner=schedule_planner,
    ).run()


if __name__ == "__main__":
    main()

