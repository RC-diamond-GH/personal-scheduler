from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    root: Path

    @property
    def config_file(self) -> Path:
        return self.root / "config.yaml"

    @property
    def constraints_file(self) -> Path:
        return self.root / "constraints.md"

    @property
    def history_dir(self) -> Path:
        return self.root / "history"

    def plan_file(self, day: date) -> Path:
        return self.history_dir / f"{day.isoformat()}.md"

