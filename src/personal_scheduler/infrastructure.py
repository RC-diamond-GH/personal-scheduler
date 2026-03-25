from __future__ import annotations

import os
import subprocess
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from personal_scheduler.models import AppPaths
from personal_scheduler.ports import Clock, Editor, FileStore, HistoryStore, IO, LongTextInput


class ConsoleIO(IO):
    def print(self, message: str) -> None:
        print(message)

    def input(self, prompt: str) -> str:
        return input(prompt)


class SubprocessEditor(Editor):
    def __init__(self, editor: str | None = None) -> None:
        self._editor = editor or os.environ.get("EDITOR", "vim")

    def open(self, path: Path) -> None:
        subprocess.run([self._editor, str(path)], check=False)


class LocalFileStore(FileStore):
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


class SystemClock(Clock):
    def today(self) -> date:
        return date.today()


class VimLongTextInput(LongTextInput):
    def __init__(self, editor: Editor, files: FileStore) -> None:
        self.editor = editor
        self.files = files

    def collect(self, seed_text: str) -> str:
        with NamedTemporaryFile("w+", suffix=".md", delete=True, encoding="utf-8") as fp:
            temp_path = Path(fp.name)
            self.files.write_text(temp_path, seed_text)
            self.editor.open(temp_path)
            return self.files.read_text(temp_path).strip()


class LocalHistoryStore(HistoryStore):
    def __init__(self, paths: AppPaths, files: FileStore) -> None:
        self.paths = paths
        self.files = files

    def save_plan(self, day: date, content: str) -> Path:
        output = self.paths.plan_file(day)
        self.files.write_text(output, content)
        return output

    def recent_plans(self, limit: int) -> list[str]:
        all_paths = self.list_plan_paths()
        return [self.files.read_text(path) for path in all_paths[:limit]]

    def list_plan_paths(self) -> list[Path]:
        if not self.paths.history_dir.exists():
            return []
        return sorted(self.paths.history_dir.glob("*.md"), reverse=True)

    def read_plan(self, path: Path) -> str:
        return self.files.read_text(path)

