from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'pending',
  title TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '',
  category TEXT NOT NULL DEFAULT '',
  brand TEXT NOT NULL DEFAULT '',
  condition_label TEXT NOT NULL DEFAULT '',
  price INTEGER,
  review_note TEXT NOT NULL DEFAULT '',
  regen_fields TEXT NOT NULL DEFAULT '',
  ai_json TEXT NOT NULL DEFAULT '',
  price_json TEXT NOT NULL DEFAULT '',
  sheet_path TEXT NOT NULL DEFAULT '',
  prompt_path TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS photos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id INTEGER NOT NULL,
  path TEXT NOT NULL UNIQUE,
  filename TEXT NOT NULL,
  taken_at REAL NOT NULL,
  position INTEGER NOT NULL,
  FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id INTEGER,
  kind TEXT NOT NULL,
  payload TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(item_id) REFERENCES items(id) ON DELETE SET NULL
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: Path) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def reset_items(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM photos")
    conn.execute("DELETE FROM items")
    conn.execute("DELETE FROM events")


def insert_group(conn: sqlite3.Connection, code: str, photo_paths: Iterable[Path], default_condition: str = "") -> int:
    cur = conn.execute(
        "INSERT INTO items(code, condition_label) VALUES (?, ?)",
        (code, default_condition),
    )
    item_id = int(cur.lastrowid)
    for position, path in enumerate(photo_paths, start=1):
        stat = path.stat()
        conn.execute(
            """
            INSERT INTO photos(item_id, path, filename, taken_at, position)
            VALUES (?, ?, ?, ?, ?)
            """,
            (item_id, str(path.resolve()), path.name, stat.st_mtime, position),
        )
    log_event(conn, item_id, "group_created", {"code": code})
    return item_id


def log_event(conn: sqlite3.Connection, item_id: int | None, kind: str, payload: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO events(item_id, kind, payload) VALUES (?, ?, ?)",
        (item_id, kind, json.dumps(payload, ensure_ascii=False)),
    )


def list_items(conn: sqlite3.Connection, status: str | None = None) -> list[sqlite3.Row]:
    if status:
        return list(conn.execute("SELECT * FROM items WHERE status=? ORDER BY code", (status,)))
    return list(conn.execute("SELECT * FROM items ORDER BY code"))


def get_item(conn: sqlite3.Connection, item_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()


def get_photos(conn: sqlite3.Connection, item_id: int) -> list[sqlite3.Row]:
    return list(conn.execute("SELECT * FROM photos WHERE item_id=? ORDER BY position", (item_id,)))


def update_item(conn: sqlite3.Connection, item_id: int, fields: dict[str, Any]) -> None:
    if not fields:
        return
    allowed = {
        "status",
        "title",
        "description",
        "category",
        "brand",
        "condition_label",
        "price",
        "review_note",
        "regen_fields",
        "ai_json",
        "price_json",
        "sheet_path",
        "prompt_path",
    }
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    keys = list(updates)
    sql = ", ".join([f"{k}=?" for k in keys] + ["updated_at=CURRENT_TIMESTAMP"])
    conn.execute(f"UPDATE items SET {sql} WHERE id=?", [updates[k] for k in keys] + [item_id])
    log_event(conn, item_id, "item_updated", updates)
