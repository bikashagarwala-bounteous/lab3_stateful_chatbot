"""
SQLite database layer — sessions and messages CRUD.
"""

import sqlite3
import json
import uuid
from datetime import datetime
from contextlib import contextmanager
from typing import List, Optional

DB_PATH = "chatbot.db"


# Connection helper
@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Schema initialisation
def init_db() -> None:
    """Create tables if they don't already exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id  TEXT    UNIQUE NOT NULL,
                title       TEXT    NOT NULL DEFAULT 'New Conversation',
                summary     TEXT,
                message_count INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT    NOT NULL,
                updated_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id      TEXT    NOT NULL,
                role            TEXT    NOT NULL CHECK(role IN ('user','model','system')),
                content         TEXT    NOT NULL,
                structured_data TEXT,
                created_at      TEXT    NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session
                ON messages(session_id, created_at);
            """
        )


# Session operations
def create_session(title: str = "New Conversation") -> str:
    """Create a new session and return its session_id."""
    session_id = str(uuid.uuid4())
    now = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (session_id, title, created_at, updated_at) VALUES (?,?,?,?)",
            (session_id, title, now, now),
        )
    return session_id


def get_all_sessions() -> List[dict]:
    """Return all sessions ordered newest-first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM sessions ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_session(session_id: str) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
    return dict(row) if row else None


def update_session_title(session_id: str, title: str) -> None:
    now = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET title=?, updated_at=? WHERE session_id=?",
            (title, now, session_id),
        )


def update_session_summary(session_id: str, summary: str) -> None:
    now = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET summary=?, updated_at=? WHERE session_id=?",
            (summary, now, session_id),
        )


def increment_message_count(session_id: str) -> None:
    now = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET message_count = message_count + 1, updated_at=? WHERE session_id=?",
            (now, session_id),
        )


def delete_session(session_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM sessions WHERE session_id=?", (session_id,))


# Message operations
def save_message(
    session_id: str,
    role: str,
    content: str,
    structured_data: Optional[dict] = None,
) -> int:
    """Persist a message and return its row id."""
    now = datetime.now().isoformat()
    structured_json = json.dumps(structured_data) if structured_data else None
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO messages (session_id, role, content, structured_data, created_at) VALUES (?,?,?,?,?)",
            (session_id, role, content, structured_json, now),
        )
        row_id = cur.lastrowid
    increment_message_count(session_id)
    return row_id


def get_messages(session_id: str) -> List[dict]:
    """Return all messages for a session ordered chronologically."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE session_id=? ORDER BY created_at ASC",
            (session_id,),
        ).fetchall()
    result = []
    for row in rows:
        dict_row = dict(row)
        if dict_row["structured_data"]:
            dict_row["structured_data"] = json.loads(dict_row["structured_data"])
        result.append(dict_row)
    return result


def get_message_count(session_id: str) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM messages WHERE session_id=? AND role IN ('user','model')",
            (session_id,),
        ).fetchone()
    return row["cnt"] if row else 0