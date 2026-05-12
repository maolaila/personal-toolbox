from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppConfig:
    raw: dict[str, Any]
    base_dir: Path
    photos_dir: Path
    work_dir: Path
    database: Path


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path).resolve()
    with config_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    paths = raw.get("paths", {})
    base_dir = config_path.parent
    photos_dir = Path(paths.get("photos_dir", base_dir / "photos")).resolve()
    work_dir = Path(paths.get("work_dir", base_dir / "work")).resolve()
    database = Path(paths.get("database", work_dir / "merukari.sqlite3")).resolve()

    return AppConfig(
        raw=raw,
        base_dir=base_dir,
        photos_dir=photos_dir,
        work_dir=work_dir,
        database=database,
    )


def ensure_work_dirs(config: AppConfig) -> None:
    config.photos_dir.mkdir(parents=True, exist_ok=True)
    config.work_dir.mkdir(parents=True, exist_ok=True)
    (config.work_dir / "sheets").mkdir(parents=True, exist_ok=True)
    (config.work_dir / "prompts").mkdir(parents=True, exist_ok=True)
    (config.work_dir / "exports").mkdir(parents=True, exist_ok=True)
