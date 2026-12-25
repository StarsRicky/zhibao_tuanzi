"""SQLite owns vectors. A published snapshot pairs one FAISS index with ordered SQLite row IDs."""

import hashlib
import os
import threading
from contextlib import contextmanager

import faiss
import numpy as np

from .config import Problem

READY = " FROM chunks c JOIN documents d ON d.id=c.document_id WHERE d.status='ready'"
MAX_VECTOR_BYTES = 32 * 1024**2


class VectorStore:
    def __init__(self, db, cfg):
        self.db = db
        self.path = cfg.faiss_index_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.model = cfg.bailian_embedding_model
        self.lock = threading.RLock()
        with db.connect(write=True) as conn:
            self.index, self.ids = self.prepare(conn, load=True)

    def prepare(self, conn, load=False):
        ids = []
        digest = hashlib.sha256()
        dim = None
        for seq, key, size in conn.execute(
            "SELECT seq,chunk_id,length(vector)" + READY + " ORDER BY seq"
        ):
            if not size or size % 4 or (dim and dim != size // 4):
                raise Problem("索引向量维度不一致，请检查向量模型", 409)
            dim = size // 4
            ids.append(seq)
            digest.update(f"{seq}:{key}\n".encode())
        if len(ids) * (dim or 0) * 4 > MAX_VECTOR_BYTES:
            raise Problem("知识库已达到向量容量限制，请先删除旧文档", 409)
        state = conn.execute("SELECT digest,model FROM snapshot").fetchone()
        if state and ids and state["model"] != self.model:
            raise Problem("请用原模型启动，清空知识库后再切换向量模型", 409)
        if (
            load
            and state
            and self.path.exists()
            and self.path.stat().st_size < MAX_VECTOR_BYTES + 1024
        ):
            raw = self.path.read_bytes()
            check = digest.copy()
            check.update(raw)
            if check.hexdigest() == state["digest"]:
                try:
                    index = faiss.deserialize_index(np.frombuffer(raw, dtype=np.uint8))
                    if index.ntotal == len(ids) and index.d == (dim or 1):
                        return index, ids
                except RuntimeError:
                    pass

        index = faiss.IndexFlatIP(dim or 1)
        rows = conn.execute("SELECT seq,vector" + READY + " ORDER BY seq")
        while batch := rows.fetchmany(128):
            if [row[0] for row in batch] != ids[
                index.ntotal : index.ntotal + len(batch)
            ]:
                raise Problem("索引顺序校验失败", 500)
            index.add(
                np.stack([np.frombuffer(row[1], dtype=np.float32) for row in batch])
            )
        if index.ntotal != len(ids):
            raise Problem("索引条数校验失败", 500)
        tmp = self.path.with_suffix(".tmp")
        try:
            with tmp.open("wb") as out:
                raw = faiss.serialize_index(index)
                digest.update(raw)
                if out.write(raw) != raw.nbytes:
                    raise OSError("incomplete index write")
                out.flush()
                os.fsync(out.fileno())
            conn.execute(
                "INSERT OR REPLACE INTO snapshot VALUES (1,?,?)",
                (digest.hexdigest(), self.model),
            )
            os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)
        return index, ids

    @contextmanager
    def update(self):
        # Mutations and rebuild see the same transaction. Publish only after commit.
        with self.lock:
            with self.db.connect(write=True) as conn:
                yield conn
                snapshot = self.prepare(conn)
            self.index, self.ids = snapshot

    def search(self, providers, query, k, threshold):
        with self.lock:
            if not self.ids:
                return []
        vector = providers.embed([query])
        with self.lock, self.db.connect() as conn:
            if not self.ids:
                return []
            if vector.shape[1] != self.index.d:
                raise Problem("查询向量与知识库维度不符", 502)
            scores, positions = self.index.search(vector, k)
            hits = []
            for score, pos in zip(scores[0], positions[0]):
                if pos < 0 or score < threshold:
                    continue
                row = conn.execute(
                    """SELECT chunk_id,content,document_id,
                    original_name AS document_name,page_number,paragraph_number,section"""
                    + READY
                    + " AND seq=?",
                    (self.ids[pos],),
                ).fetchone()
                source = dict(row)
                hits.append(
                    {
                        "chunk_id": source.pop("chunk_id"),
                        "content": source.pop("content"),
                        "score": float(score),
                        "source": source,
                    }
                )
            return hits
