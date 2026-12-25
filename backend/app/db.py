import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import Problem


def now():
    return datetime.now(timezone.utc).isoformat()


SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(
    id TEXT PRIMARY KEY, original_name TEXT NOT NULL, stored_name TEXT UNIQUE NOT NULL,
    file_type TEXT NOT NULL, file_size INTEGER NOT NULL, checksum TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending','processing','ready','failed')),
    chunk_count INTEGER NOT NULL DEFAULT 0, error_message TEXT,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks(
    seq INTEGER PRIMARY KEY AUTOINCREMENT, chunk_id TEXT UNIQUE NOT NULL,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    content TEXT NOT NULL, page_number INTEGER, paragraph_number INTEGER,
    section TEXT, vector BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS chunks_by_document ON chunks(document_id);
CREATE TABLE IF NOT EXISTS snapshot(
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    digest TEXT NOT NULL, model TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history(
    request_id TEXT PRIMARY KEY, owner TEXT NOT NULL, question TEXT NOT NULL,
    response TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS history_by_owner ON history(owner, created_at DESC);
"""


class Database:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            conn.execute(
                """UPDATE documents SET status='failed', error_message=?, updated_at=?
                   WHERE status='processing'""",
                ("处理时服务中断，请重试", now()),
            )

    @contextmanager
    def connect(self, write=False):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            with conn:
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn
        finally:
            conn.close()


def document(conn, doc_id):
    row = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
    if not row:
        raise Problem("文档不存在", 404)
    return dict(row)
