import json
import secrets
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException

from .config import Problem, Settings
from .db import Database, document, now
from .documents import Library
from .index import VectorStore
from .providers import Providers
from .rag import ask


class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    top_k: int | None = Field(None, ge=1, le=10, strict=True)


class Chat(Query):
    question: str = Field(min_length=1, max_length=1000)


class Search(Query):
    query: str = Field(min_length=1, max_length=1000)
    score_threshold: float | None = Field(None, ge=-1, le=1)


def error(message, status):
    return JSONResponse(
        {"error": {"message": message, "status": status}}, status_code=status
    )


def library(request: Request) -> Library:
    return request.app.state.library


Lib = Annotated[Library, Depends(library)]


def create_app(cfg=None, transport=None):
    cfg = cfg or Settings()

    @asynccontextmanager
    async def lifespan(app):
        with httpx.Client(
            transport=transport, timeout=httpx.Timeout(45, connect=5)
        ) as client:
            store = VectorStore(Database(cfg.database_path), cfg)
            lib = Library(store, cfg, Providers(cfg, client))
            app.state.library = lib
            try:
                yield
            finally:
                lib.close()

    app = FastAPI(title="知宝团子", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[cfg.cors_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(Problem)
    async def problem(request, exc):
        return error(exc.message, exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error("请求参数无效，请检查必填项、文本长度和取值范围", 422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return error("请求无法处理", exc.status_code)

    @app.exception_handler(Exception)
    async def failed(request, exc):
        return error("服务异常，请稍后再试", 500)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/ready")
    def ready(lib: Lib):
        with lib.db.connect() as conn:
            count = conn.execute(
                "SELECT count(*) FROM documents WHERE status='ready'"
            ).fetchone()[0]
        if not lib.worker.is_alive():
            raise Problem("文档处理服务不可用", 503)
        return {
            "status": "ready",
            "documents": count,
            "max_upload_mb": cfg.max_upload_mb,
        }

    @app.get("/api/documents")
    def documents(lib: Lib):
        with lib.db.connect() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM documents ORDER BY created_at DESC"
                )
            ]

    @app.post("/api/documents/upload", status_code=202)
    def upload(file: UploadFile, lib: Lib):
        return lib.upload(file)

    @app.get("/api/documents/{uid}")
    def detail(uid: str, lib: Lib):
        with lib.db.connect() as conn:
            return document(conn, uid)

    @app.delete("/api/documents/{uid}", status_code=204)
    def delete(uid: str, lib: Lib):
        lib.delete(uid)

    @app.post("/api/documents/{uid}/retry", status_code=202)
    def retry(uid: str, lib: Lib):
        return lib.retry(uid)

    @app.post("/api/retrieval/search")
    def search(body: Search, request: Request, lib: Lib):
        token = cfg.internal_api_token.get_secret_value().strip()
        if not token or token.startswith("replace_"):
            raise Problem("内部检索未启用", 503)
        if not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            ("Bearer " + token).encode(),
        ):
            raise Problem("内部 Token 无效", 401)
        threshold = (
            cfg.retrieval_score_threshold
            if body.score_threshold is None
            else body.score_threshold
        )
        return {
            "results": lib.store.search(
                lib.providers, body.query, body.top_k or cfg.retrieval_top_k, threshold
            )
        }

    @app.post("/api/chat")
    def chat(body: Chat, request: Request, response: Response, lib: Lib):
        owner = request.cookies.get("dango_history") or secrets.token_urlsafe(32)
        result = ask(lib, body.question, body.top_k or cfg.retrieval_top_k)
        result.update(question=body.question, created_at=now())
        with lib.db.connect(True) as conn:
            conn.execute(
                "INSERT INTO history VALUES (?,?,?,?,?)",
                (
                    result["request_id"],
                    owner,
                    body.question,
                    json.dumps(result, ensure_ascii=False),
                    result["created_at"],
                ),
            )
            conn.execute(
                """DELETE FROM history WHERE owner=? AND request_id NOT IN
                (SELECT request_id FROM history WHERE owner=? ORDER BY created_at DESC LIMIT 50)""",
                (owner, owner),
            )
        response.set_cookie(
            "dango_history",
            owner,
            httponly=True,
            samesite="lax",
            max_age=30 * 86400,
            secure=cfg.app_env == "production",
        )
        return result

    @app.get("/api/chat/history")
    def history(request: Request, lib: Lib):
        with lib.db.connect() as conn:
            return [
                json.loads(row[0])
                for row in conn.execute(
                    "SELECT response FROM history WHERE owner=? ORDER BY created_at DESC",
                    (request.cookies.get("dango_history"),),
                )
            ]

    @app.delete("/api/chat/history", status_code=204)
    def clear(request: Request, lib: Lib):
        with lib.db.connect(True) as conn:
            conn.execute(
                "DELETE FROM history WHERE owner=?",
                (request.cookies.get("dango_history"),),
            )

    return app


app = create_app()
