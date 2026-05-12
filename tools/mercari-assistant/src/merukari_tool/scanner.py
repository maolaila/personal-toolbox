from __future__ import annotations

from pathlib import Path

from .config import AppConfig
from .db import insert_group, reset_items

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}


def find_images(photos_dir: Path) -> list[Path]:
    if not photos_dir.exists():
        return []
    return sorted(
        [p for p in photos_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS],
        key=lambda p: (p.stat().st_mtime, str(p).lower()),
    )


def group_by_time(paths: list[Path], max_gap_seconds: int, max_photos_per_item: int) -> list[list[Path]]:
    groups: list[list[Path]] = []
    current: list[Path] = []
    previous_time: float | None = None

    for path in paths:
        mtime = path.stat().st_mtime
        should_start = False
        if previous_time is not None and mtime - previous_time > max_gap_seconds:
            should_start = True
        if current and len(current) >= max_photos_per_item:
            should_start = True
        if should_start:
            groups.append(current)
            current = []
        current.append(path)
        previous_time = mtime

    if current:
        groups.append(current)
    return groups


def scan_photos(config: AppConfig, conn, reset: bool = True) -> int:
    grouping = config.raw.get("grouping", {})
    defaults = config.raw.get("defaults", {})
    max_gap = int(grouping.get("max_gap_seconds", 180))
    max_photos = int(grouping.get("max_photos_per_item", 10))
    default_condition = str(defaults.get("condition", ""))

    if reset:
        reset_items(conn)

    images = find_images(config.photos_dir)
    groups = group_by_time(images, max_gap, max_photos)
    for index, group in enumerate(groups, start=1):
        code = f"P{index:04d}"
        insert_group(conn, code, group, default_condition=default_condition)
    return len(groups)
