"""Persistent project memory storage for NEXUS Omega.

This module owns memory read/write operations while the application owns
request validation, authentication, and audit events.
"""
from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path


def _connect(db_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path, timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA busy_timeout=20000")
    return connection


def save_memory(project_id: str, kind: str, content: str,
                db_path: str | Path) -> dict:
    memory_id = str(uuid.uuid4())
    with _connect(db_path) as connection:
        connection.execute(
            "INSERT INTO memories(id, project_id, kind, content, created_at) "
            "VALUES(?,?,?,?,datetime('now'))",
            (memory_id, project_id, kind, content),
        )
        row = connection.execute(
            "SELECT * FROM memories WHERE id=?", (memory_id,)
        ).fetchone()
    return dict(row)


def list_memories(project_id: str, db_path: str | Path,
                  limit: int = 100) -> list[dict]:
    safe_limit = max(1, min(int(limit), 500))
    with _connect(db_path) as connection:
        rows = connection.execute(
            "SELECT * FROM memories WHERE project_id=? "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (project_id, safe_limit),
        ).fetchall()
    return [dict(row) for row in rows]


def delete_memory(memory_id: str, project_id: str,
                  db_path: str | Path) -> bool:
    with _connect(db_path) as connection:
        cursor = connection.execute(
            "DELETE FROM memories WHERE id=? AND project_id=?",
            (memory_id, project_id),
        )
    return cursor.rowcount > 0
