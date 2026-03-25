from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Protocol


class IO(Protocol):
    def print(self, message: str) -> None:
        ...

    def input(self, prompt: str) -> str:
        ...


class Editor(Protocol):
    def open(self, path: Path) -> None:
        ...


class FileStore(Protocol):
    def exists(self, path: Path) -> bool:
        ...

    def mkdir(self, path: Path) -> None:
        ...

    def write_if_missing(self, path: Path, content: str) -> None:
        ...

    def read_text(self, path: Path) -> str:
        ...

    def write_text(self, path: Path, content: str) -> None:
        ...


class Clock(Protocol):
    def today(self) -> date:
        ...


class LongTextInput(Protocol):
    def collect(self, seed_text: str) -> str:
        ...


class HistoryStore(Protocol):
    def save_plan(self, day: date, content: str) -> Path:
        ...

    def recent_plans(self, limit: int) -> list[str]:
        ...

    def list_plan_paths(self) -> list[Path]:
        ...

    def read_plan(self, path: Path) -> str:
        ...

