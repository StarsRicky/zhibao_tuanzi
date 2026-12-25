import hashlib
import logging
import sqlite3
import threading
from pathlib import Path
from uuid import uuid4

from .chunking import split
from .config import Problem
from .db import document, now
from .parser import parse
from .providers import Providers

TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
log = logging.getLogger("uvicorn.error")


class Library:
    def __init__(self, store, cfg, providers: Providers):
        self.db = store.db
        self.store = store
        self.cfg = cfg
        self.providers = providers
        cfg.upload_dir.mkdir(parents=True, exist_ok=True)
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()

    def close(self):
        self.stop.set()
        self.wake.set()
        self.worker.join()

    def upload(self, file):
        name = Path((file.filename or "").replace(chr(92), "/")).name.strip()
        ext = Path(name).suffix.lower()
        if ext == ".doc":
            raise Problem("不支持旧版 DOC，请另存为 DOCX 后上传", 415)
        if ext not in TYPES or file.content_type != TYPES[ext]:
            raise Problem("仅支持类型与扩展名一致的 PDF 和 DOCX", 415)
        if len(name) > 255:
            raise Problem("文件名过长")
        uid = uuid4().hex
        path = self.cfg.upload_dir / (uid + ext)
        digest = hashlib.sha256()
        total = 0
        try:
            with path.open("xb") as out:
                while buf := file.file.read(65536):
                    total += len(buf)
                    if total > self.cfg.max_upload_mb * 1024**2:
                        raise Problem(
                            f"单个文件不能超过 {self.cfg.max_upload_mb} MB", 413
                        )
                    digest.update(buf)
                    out.write(buf)
            if not total:
                raise Problem("不能上传空文件")
            with self.db.connect(True) as conn:
                stamp = now()
                conn.execute(
                    """INSERT INTO documents
                    (id,original_name,stored_name,file_type,file_size,checksum,status,created_at,updated_at)
                    VALUES (?,?,?,?,?,?,'pending',?,?)""",
                    (
                        uid,
                        name,
                        path.name,
                        ext[1:],
                        total,
                        digest.hexdigest(),
                        stamp,
                        stamp,
                    ),
                )
                row = document(conn, uid)
        except Exception as exc:
            path.unlink(missing_ok=True)
            if isinstance(exc, sqlite3.IntegrityError):
                raise Problem("此文件已存在，请勿重复上传", 409) from None
            raise
        self.wake.set()
        return row

    def retry(self, uid):
        with self.db.connect(True) as conn:
            if document(conn, uid)["status"] != "failed":
                raise Problem("只有失败的文档可以重试", 409)
            conn.execute(
                "UPDATE documents SET status='pending',error_message=NULL,updated_at=? WHERE id=?",
                (now(), uid),
            )
            row = document(conn, uid)
        self.wake.set()
        return row

    def delete(self, uid):
        with self.store.update() as conn:
            row = document(conn, uid)
            if row["status"] == "processing":
                raise Problem("文档正在处理，请稍后再删除", 409)
            conn.execute("DELETE FROM documents WHERE id=?", (uid,))
        try:
            (self.cfg.upload_dir / row["stored_name"]).unlink(missing_ok=True)
        except OSError:
            log.error("Failed to clean upload %s", uid)

    def run(self):
        while not self.stop.is_set():
            self.wake.clear()
            with self.db.connect(True) as conn:
                row = conn.execute(
                    "SELECT * FROM documents WHERE status='pending' ORDER BY created_at LIMIT 1"
                ).fetchone()
                if row:
                    conn.execute(
                        "UPDATE documents SET status='processing', updated_at=? WHERE id=?",
                        (now(), row["id"]),
                    )
            if not row:
                self.wake.wait(30)
                continue
            try:
                self.process(row)
            except Exception as exc:
                log.warning("Document %s failed (%s)", row["id"], type(exc).__name__)
                message = (
                    exc.message
                    if isinstance(exc, Problem)
                    else "文档处理或索引写入失败，请稍后重试"
                )
                with self.db.connect(True) as conn:
                    conn.execute(
                        "UPDATE documents SET status='failed',error_message=?,updated_at=? WHERE id=?",
                        (message, now(), row["id"]),
                    )

    def process(self, row):
        blocks = parse(self.cfg.upload_dir / row["stored_name"])
        chunks = split(blocks, row["id"], self.cfg)
        vectors = self.providers.embed(
            [
                (c["section"] + "\n" if c["section"] else "") + c["content"]
                for c in chunks
            ]
        )
        with self.store.update() as conn:
            conn.executemany(
                """INSERT INTO chunks
                (chunk_id,document_id,content,page_number,paragraph_number,section,vector)
                VALUES (:chunk_id,:document_id,:content,:page_number,:paragraph_number,:section,:vector)""",
                (
                    dict(c, vector=v.tobytes())
                    for c, v in zip(chunks, vectors, strict=True)
                ),
            )
            conn.execute(
                "UPDATE documents SET status='ready',chunk_count=?,updated_at=? WHERE id=?",
                (len(chunks), now(), row["id"]),
            )
