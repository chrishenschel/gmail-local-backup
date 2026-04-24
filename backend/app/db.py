import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Generator, List, Optional

from .config import settings


def ensure_dirs() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.eml_dir.mkdir(parents=True, exist_ok=True)
    settings.attachments_dir.mkdir(parents=True, exist_ok=True)
    settings.auth_token_path.parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(settings.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def transaction() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with transaction() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS messages (
                gmail_id TEXT PRIMARY KEY,
                thread_id TEXT NOT NULL,
                primary_folder TEXT NOT NULL DEFAULT 'other',
                label_ids TEXT NOT NULL DEFAULT '',
                subject TEXT NOT NULL DEFAULT '',
                sender TEXT NOT NULL DEFAULT '',
                recipients TEXT NOT NULL DEFAULT '',
                date_iso TEXT NOT NULL DEFAULT '',
                snippet TEXT NOT NULL DEFAULT '',
                body_text TEXT NOT NULL DEFAULT '',
                body_html TEXT NOT NULL DEFAULT '',
                eml_path TEXT NOT NULL,
                internal_date INTEGER NOT NULL DEFAULT 0,
                has_attachments INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                gmail_message_id TEXT NOT NULL REFERENCES messages(gmail_id) ON DELETE CASCADE,
                filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                file_path TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sync_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                gmail_id UNINDEXED,
                subject,
                sender,
                recipients,
                body_text,
                snippet
            );
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_thread_id ON messages(thread_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_internal_date ON messages(internal_date)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_primary_folder ON messages(primary_folder)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_attachments_message_id ON attachments(gmail_message_id)")
        _ensure_messages_columns(conn)


def _ensure_messages_columns(conn: sqlite3.Connection) -> None:
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(messages)").fetchall()}
    if "primary_folder" not in existing:
        conn.execute("ALTER TABLE messages ADD COLUMN primary_folder TEXT NOT NULL DEFAULT 'other'")
    if "label_ids" not in existing:
        conn.execute("ALTER TABLE messages ADD COLUMN label_ids TEXT NOT NULL DEFAULT ''")


def upsert_message(
    conn: sqlite3.Connection,
    *,
    gmail_id: str,
    thread_id: str,
    primary_folder: str,
    label_ids: str,
    subject: str,
    sender: str,
    recipients: str,
    date_iso: str,
    snippet: str,
    body_text: str,
    body_html: str,
    eml_path: str,
    internal_date: int,
    has_attachments: bool,
) -> None:
    now = datetime.now(tz=timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO messages (
            gmail_id, thread_id, primary_folder, label_ids, subject, sender, recipients, date_iso, snippet,
            body_text, body_html, eml_path, internal_date, has_attachments, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(gmail_id) DO UPDATE SET
            thread_id=excluded.thread_id,
            primary_folder=excluded.primary_folder,
            label_ids=excluded.label_ids,
            subject=excluded.subject,
            sender=excluded.sender,
            recipients=excluded.recipients,
            date_iso=excluded.date_iso,
            snippet=excluded.snippet,
            body_text=excluded.body_text,
            body_html=excluded.body_html,
            eml_path=excluded.eml_path,
            internal_date=excluded.internal_date,
            has_attachments=excluded.has_attachments,
            updated_at=excluded.updated_at
        """,
        (
            gmail_id,
            thread_id,
            primary_folder,
            label_ids,
            subject,
            sender,
            recipients,
            date_iso,
            snippet,
            body_text,
            body_html,
            eml_path,
            internal_date,
            int(has_attachments),
            now,
        ),
    )
    conn.execute("DELETE FROM messages_fts WHERE gmail_id = ?", (gmail_id,))
    conn.execute(
        "INSERT INTO messages_fts (gmail_id, subject, sender, recipients, body_text, snippet) VALUES (?, ?, ?, ?, ?, ?)",
        (gmail_id, subject, sender, recipients, body_text, snippet),
    )


def replace_attachments(conn: sqlite3.Connection, gmail_id: str, attachments: List[Dict]) -> None:
    conn.execute("DELETE FROM attachments WHERE gmail_message_id = ?", (gmail_id,))
    for item in attachments:
        conn.execute(
            """
            INSERT INTO attachments (gmail_message_id, filename, mime_type, size_bytes, file_path)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                gmail_id,
                item["filename"],
                item["mime_type"],
                item["size_bytes"],
                item["file_path"],
            ),
        )


def set_sync_state(conn: sqlite3.Connection, key: str, value: str) -> None:
    now = datetime.now(tz=timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO sync_state (key, value, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
        """,
        (key, value, now),
    )


def get_sync_state(key: str) -> Optional[str]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None
    finally:
        conn.close()
