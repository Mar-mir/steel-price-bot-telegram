# -*- coding: utf-8 -*-
"""
پایگاه داده محلی برای ذخیره‌ی پیام‌هایkező پردازش‌شده
(برای جلوگیری از تکرار انتشار)
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "bot.db"


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            channel     TEXT    NOT NULL,
            msg_id      INTEGER NOT NULL,
            msg_date    TEXT    NOT NULL,
            content_hash TEXT    NOT NULL UNIQUE,
            status      TEXT    NOT NULL DEFAULT 'pending',
            published   INTEGER DEFAULT 0,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_msg_hash
            ON messages(content_hash);
        CREATE INDEX IF NOT EXISTS idx_channel_msg
            ON messages(channel, msg_id);
        CREATE INDEX IF NOT EXISTS idx_published
            ON messages(published);
    """)
    conn.close()


def is_processed(content_hash: str) -> bool:
    conn = get_db()
    row = conn.execute(
        "SELECT 1 FROM messages WHERE content_hash = ? AND published = 1",
        (content_hash,),
    ).fetchone()
    conn.close()
    return bool(row)


def mark_processed(
    channel: str,
    msg_id: int,
    msg_date: str,
    content_hash: str,
    status: str = "processed",
) -> None:
    conn = get_db()
    conn.execute(
        """INSERT OR IGNORE INTO messages
           (channel, msg_id, msg_date, content_hash, status)
           VALUES (?, ?, ?, ?, ?)""",
        (channel, msg_id, msg_date, content_hash, status),
    )
    conn.commit()
    conn.close()


def mark_published(content_hash: str) -> None:
    conn = get_db()
    conn.execute(
        "UPDATE messages SET published = 1, status = 'published', "
        "updated_at = datetime('now') WHERE content_hash = ?",
        (content_hash,),
    )
    conn.commit()
    conn.close()
