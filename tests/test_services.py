from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from personal_scheduler.agents import ConstraintRefiner, SchedulePlanner
from personal_scheduler.models import AppPaths
from personal_scheduler.ports import Clock, Editor, FileStore, HistoryStore, IO, LongTextInput
from personal_scheduler.services import (
    BootstrapService,
    ConfigService,
    HistoryService,
    InitializationWizard,
    PlanService,
)


class FakeIO(IO):
    def __init__(self, answers: list[str] | None = None) -> None:
        self.answers = answers or []
        self.messages: list[str] = []

    def print(self, message: str) -> None:
        self.messages.append(message)

    def input(self, prompt: str) -> str:
        self.messages.append(prompt)
        if self.answers:
            return self.answers.pop(0)
        return ""


class FakeEditor(Editor):
    def __init__(self) -> None:
        self.opened: list[Path] = []

    def open(self, path: Path) -> None:
        self.opened.append(path)


class LocalTestStore(FileStore):
    def exists(self, path: Path) -> bool:
        return path.exists()

    def mkdir(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)

    def write_if_missing(self, path: Path, content: str) -> None:
        if not path.exists():
            path.write_text(content, encoding="utf-8")

    def read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def write_text(self, path: Path, content: str) -> None:
        path.write_text(content, encoding="utf-8")


class FakeClock(Clock):
    def __init__(self, current: date) -> None:
        self.current = current

    def today(self) -> date:
        return self.current


class FakeLongTextInput(LongTextInput):
    def __init__(self, value: str = "") -> None:
        self.value = value
        self.seed_calls: list[str] = []

    def collect(self, seed_text: str) -> str:
        self.seed_calls.append(seed_text)
        return self.value


class InMemoryHistoryStore(HistoryStore):
    def __init__(self, base: Path, initial: list[str] | None = None) -> None:
        self.base = base
        self.base.mkdir(parents=True, exist_ok=True)
        self.saved: dict[Path, str] = {}
        self.initial = initial or []

    def save_plan(self, day: date, content: str) -> Path:
        path = self.base / f"{day.isoformat()}.md"
        self.saved[path] = content
        path.write_text(content, encoding="utf-8")
        return path

    def recent_plans(self, limit: int) -> list[str]:
        return self.initial[:limit]

    def list_plan_paths(self) -> list[Path]:
        paths = sorted(self.base.glob("*.md"), reverse=True)
        return paths

    def read_plan(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")


class FakeConstraintRefiner(ConstraintRefiner):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, date]] = []

    def refine(self, global_constraints: str, today_note: str, day: date) -> str:
        self.calls.append((global_constraints, today_note, day))
        return f"refined::{today_note}"


class FakeSchedulePlanner(SchedulePlanner):
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str], date]] = []

    def plan(self, refined_constraints: str, recent_plans: list[str], day: date) -> str:
        self.calls.append((refined_constraints, recent_plans, day))
        return f"# plan for {day.isoformat()}\n\n{refined_constraints}"


class ServiceTests(unittest.TestCase):
    def test_initialization_wizard_creates_base_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "psched"
            paths = AppPaths(root=root)
            io = FakeIO(answers=["", ""])
            editor = FakeEditor()
            files = LocalTestStore()
            wizard = InitializationWizard(paths, io, files, editor)

            wizard.run()

            self.assertTrue(paths.root.exists())
            self.assertTrue(paths.history_dir.exists())
            self.assertTrue(paths.config_file.exists())
            self.assertTrue(paths.constraints_file.exists())
            self.assertEqual([paths.config_file, paths.constraints_file], editor.opened)

    def test_bootstrap_only_runs_wizard_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "psched"
            paths = AppPaths(root=root)
            io = FakeIO(answers=["", ""])
            editor = FakeEditor()
            files = LocalTestStore()
            wizard = InitializationWizard(paths, io, files, editor)
            bootstrap = BootstrapService(paths, files, wizard)

            bootstrap.ensure_initialized()
            first_opens = len(editor.opened)
            bootstrap.ensure_initialized()

            self.assertEqual(first_opens, len(editor.opened))

    def test_bootstrap_repairs_partial_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "psched"
            root.mkdir(parents=True, exist_ok=True)
            paths = AppPaths(root=root)
            io = FakeIO(answers=["", ""])
            editor = FakeEditor()
            files = LocalTestStore()
            wizard = InitializationWizard(paths, io, files, editor)
            bootstrap = BootstrapService(paths, files, wizard)

            bootstrap.ensure_initialized()

            self.assertTrue(paths.history_dir.exists())
            self.assertTrue(paths.config_file.exists())
            self.assertTrue(paths.constraints_file.exists())

    def test_config_service_default_edits_constraints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AppPaths(root=Path(tmp) / "psched")
            io = FakeIO(answers=[""])
            editor = FakeEditor()
            service = ConfigService(paths, io, editor)

            service.run()

            self.assertEqual([paths.constraints_file], editor.opened)

    def test_config_service_can_edit_llm_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AppPaths(root=Path(tmp) / "psched")
            io = FakeIO(answers=["1"])
            editor = FakeEditor()
            service = ConfigService(paths, io, editor)

            service.run()

            self.assertEqual([paths.config_file], editor.opened)

    def test_plan_service_uses_two_stage_agents_and_saves_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AppPaths(root=Path(tmp) / "psched")
            files = LocalTestStore()
            files.mkdir(paths.root)
            files.mkdir(paths.history_dir)
            files.write_text(paths.constraints_file, "global constraints")

            io = FakeIO(answers=["今天专注工作", "n"])
            editor = FakeEditor()
            history = InMemoryHistoryStore(paths.history_dir, initial=["h1", "h2"])
            long_text = FakeLongTextInput(value="multi-line note")
            clock = FakeClock(date(2026, 3, 25))
            refiner = FakeConstraintRefiner()
            planner = FakeSchedulePlanner()

            service = PlanService(
                paths=paths,
                io=io,
                files=files,
                history=history,
                long_text_input=long_text,
                clock=clock,
                editor=editor,
                constraint_refiner=refiner,
                schedule_planner=planner,
            )

            service.run()

            self.assertEqual(1, len(refiner.calls))
            self.assertEqual(
                ("global constraints", "今天专注工作", date(2026, 3, 25)), refiner.calls[0]
            )
            self.assertEqual(1, len(planner.calls))
            refined, recent, day = planner.calls[0]
            self.assertEqual("refined::今天专注工作", refined)
            self.assertEqual(["h1", "h2"], recent)
            self.assertEqual(date(2026, 3, 25), day)
            output_path = paths.history_dir / "2026-03-25.md"
            self.assertTrue(output_path.exists())
            self.assertEqual([], editor.opened)
            self.assertEqual([], long_text.seed_calls)

    def test_plan_service_supports_vim_input_and_manual_adjustment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = AppPaths(root=Path(tmp) / "psched")
            files = LocalTestStore()
            files.mkdir(paths.root)
            files.mkdir(paths.history_dir)
            files.write_text(paths.constraints_file, "global constraints")

            io = FakeIO(answers=["v", "y"])
            editor = FakeEditor()
            history = InMemoryHistoryStore(paths.history_dir, initial=[])
            long_text = FakeLongTextInput(value="今天很累")
            clock = FakeClock(date(2026, 3, 26))
            refiner = FakeConstraintRefiner()
            planner = FakeSchedulePlanner()

            service = PlanService(
                paths=paths,
                io=io,
                files=files,
                history=history,
                long_text_input=long_text,
                clock=clock,
                editor=editor,
                constraint_refiner=refiner,
                schedule_planner=planner,
            )

            service.run()

            self.assertEqual(["# 输入今天的特殊要求或心情\n"], long_text.seed_calls)
            self.assertEqual([paths.history_dir / "2026-03-26.md"], editor.opened)

    def test_history_service_view_mode_prints_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            history_dir = Path(tmp) / "history"
            store = InMemoryHistoryStore(history_dir)
            target = history_dir / "2026-03-20.md"
            target.write_text("hello history", encoding="utf-8")

            io = FakeIO(answers=["1", "v"])
            editor = FakeEditor()
            service = HistoryService(io=io, history=store, editor=editor)

            service.run()

            self.assertEqual([], editor.opened)
            self.assertIn("hello history", io.messages)

    def test_history_service_edit_mode_opens_editor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            history_dir = Path(tmp) / "history"
            store = InMemoryHistoryStore(history_dir)
            target = history_dir / "2026-03-20.md"
            target.write_text("hello history", encoding="utf-8")

            io = FakeIO(answers=["1", "e"])
            editor = FakeEditor()
            service = HistoryService(io=io, history=store, editor=editor)

            service.run()

            self.assertEqual([target], editor.opened)


if __name__ == "__main__":
    unittest.main()

