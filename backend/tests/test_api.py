import json
import time

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient
from test_pipeline import word

from app.config import Settings
from app.documents import TYPES
from app.main import create_app
from app.rag import UNKNOWN


class ProviderStub:
    def __init__(self):
        self.calls = []
        self.fail = False

    def __call__(self, request):
        payload = json.loads(request.content)
        self.calls.append(payload)
        if request.url.path.endswith("/embeddings"):
            if self.fail:
                return httpx.Response(400, text="should never be logged")

            def vector(text):
                if "外星人" in text:
                    return [0, 0, 7]
                return [0, 3, 0] if "年假" in text else [6, 0, 0]

            # Reverse order deliberately to test the provider's index field.
            rows = [
                {"index": i, "embedding": vector(t)}
                for i, t in enumerate(payload["input"])
            ]
            return httpx.Response(200, json={"data": rows[::-1]})
        assert request.url.path.endswith("/chat/completions")
        assert payload["messages"][0]["role"] == "system"
        assert (
            "年假"
            in json.loads(payload["messages"][1]["content"])["passages"][0]["text"]
        )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "提前三天申请。[1] 见制度[1]"}}]},
        )


@pytest.fixture
def setup(tmp_path):
    cfg = Settings(
        _env_file=None,
        database_path=tmp_path / "db",
        upload_dir=tmp_path / "uploads",
        faiss_index_path=tmp_path / "test.faiss",
        bailian_api_key="mock",
        deepseek_api_key="mock",
        internal_api_token="test-token",
        app_env="development",
        retrieval_score_threshold=0.25,
        max_upload_mb=1,
    )
    stub = ProviderStub()
    return cfg, stub


def open_client(cfg, stub):
    return TestClient(
        create_app(cfg, httpx.MockTransport(stub)), raise_server_exceptions=False
    )


@pytest.fixture
def client(setup):
    with open_client(*setup) as c:
        yield c


DOCS = "/api/documents"
CHAT = "/api/chat"
SEARCH = "/api/retrieval/search"
TOKEN = {"Authorization": "Bearer test-token"}


def upload(c, data, name="手册.docx", mime=TYPES[".docx"]):
    return c.post(DOCS + "/upload", files={"file": (name, data, mime)})


def wait(c, uid, status="ready"):
    for _ in range(250):
        row = c.get(DOCS + "/" + uid).json()
        if row["status"] in ["ready", "failed"]:
            assert row["status"] == status, row
            return row
        time.sleep(0.02)
    pytest.fail("worker timeout")


def add(c, *texts):
    response = upload(c, word(*texts))
    assert response.status_code == 202
    return wait(c, response.json()["id"])


def search(c, query="年假"):
    res = c.post(SEARCH, json={"query": query}, headers=TOKEN)
    assert res.status_code == 200
    return res.json()["results"]


def test_health_and_access(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/ready").status_code == 200
    for headers in [{}, {"Authorization": "Bearer wrong"}]:
        assert (
            client.post(SEARCH, headers=headers, json={"query": "q"}).status_code == 401
        )
    assert search(client) == []
    for value in [0, 11, 2.2]:
        assert (
            client.post(
                SEARCH, headers=TOKEN, json={"query": "q", "top_k": value}
            ).status_code
            == 422
        )
        assert (
            client.post(CHAT, json={"question": "q", "top_k": value}).status_code == 422
        )
    assert client.post(CHAT, json={"question": "   "}).status_code == 422


def test_pdf_upload_to_retrieval(client):
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page().insert_text((30, 40), "Corporate travel policy")
        result = upload(client, pdf.tobytes(), "travel.pdf", TYPES[".pdf"])
    row = wait(client, result.json()["id"])
    (hit,) = search(client, "travel")
    assert hit["source"] == dict(
        document_id=row["id"],
        document_name="travel.pdf",
        page_number=2,
        paragraph_number=None,
        section=None,
    )


def test_empty_library_uses_no_providers(client, setup):
    _, stub = setup
    res = client.post(CHAT, json={"question": "年假需要提前几天申请？"})
    assert res.json()["answer"] == UNKNOWN and not stub.calls


def test_recovery_after_uncommitted_file_swap(setup):
    cfg, stub = setup
    with open_client(cfg, stub) as c:
        row = add(c, "年假规定")
        store = c.app.state.library.store
        # Simulate a crashed process after rename but before SQLite commit.
        with pytest.raises(RuntimeError):
            with store.db.connect(write=True) as conn:
                conn.execute("DELETE FROM documents")
                store.prepare(conn)
                raise RuntimeError("interrupted")
    with open_client(cfg, stub) as c:
        assert search(c)[0]["source"]["document_id"] == row["id"]


def test_duplicate_and_validation(client):
    file = word("企业规定")
    assert upload(client, file).status_code == 202
    assert upload(client, file, "duplicate.docx").status_code == 409
    assert len(client.get(DOCS).json()) == 1
    for name, data, mime, status in [
        ("old.doc", file, "application/msword", 415),
        ("bad.txt", file, "text/plain", 415),
        ("test.pdf", file, "text/plain", 415),
        ("empty.pdf", b"", TYPES[".pdf"], 400),
        ("big.pdf", b"0" * (1024**2 + 1), TYPES[".pdf"], 413),
    ]:
        res = upload(client, data, name, mime)
        assert res.status_code == status and res.json()["error"]["message"]
    row = upload(client, b"not a pdf", "bad.pdf", TYPES[".pdf"]).json()
    assert "无法解析" in wait(client, row["id"], "failed")["error_message"]


def test_search_and_history(client, setup):
    _, stub = setup
    add(client, "差旅费按实际金额报销", "年假至少提前三天申请")
    (hit,) = search(client)
    assert hit["source"]["paragraph_number"] == 4 and hit["score"] == pytest.approx(1)
    assert hit["source"]["document_name"] == "手册.docx"
    assert hit["content"] == "年假至少提前三天申请"
    res = client.post(CHAT, json={"question": "年假怎么申请？"}).json()
    (citation,) = res["citations"]
    assert citation["chunk_id"] == hit["chunk_id"] and citation["paragraph_number"] == 4
    count = len(stub.calls)
    empty = client.post(CHAT, json={"question": "外星人"}).json()
    assert empty["answer"] == UNKNOWN and empty["retrieval_results"] == []
    assert len(stub.calls) == count + 1 and "input" in stub.calls[-1]
    assert len(client.get(CHAT + "/history").json()) == 2
    client.cookies.clear()
    assert client.get(CHAT + "/history").json() == []
    client.post(CHAT, json={"question": "外星人"})
    assert client.delete(CHAT + "/history").status_code == 204
    assert not client.get(CHAT + "/history").json()


def test_index_restore_delete_and_interrupted_task(setup):
    cfg, stub = setup
    with open_client(cfg, stub) as c:
        first = add(c, "差旅规定")
        second = add(c, "年假流程")
        (hit,) = search(c)
        assert hit["source"]["document_id"] == second["id"]
        assert c.delete(DOCS + "/" + first["id"]).status_code == 204
        assert search(c, "差旅") == [] and search(c) == [hit]
        assert not (cfg.upload_dir / first["stored_name"]).exists()
        db = c.app.state.library.db
        with db.connect(True) as conn:
            assert conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
            conn.execute("""INSERT INTO documents VALUES
                ('interrupted','test','test','pdf',2,'x','processing',0,NULL,'','')""")
    for state in ("load", "missing", "broken"):
        if state == "missing":
            cfg.faiss_index_path.unlink()
        if state == "broken":
            cfg.faiss_index_path.write_bytes(b"bad")
        with open_client(cfg, stub) as c:
            assert c.get(DOCS + "/interrupted").json()["status"] == "failed"
            assert search(c) == [hit]
            assert cfg.faiss_index_path.stat().st_size > 3


def test_rebuild_rollback(client, setup, monkeypatch):
    cfg, _ = setup
    row = add(client, "年假规定")
    old = cfg.faiss_index_path.read_bytes()

    def fail(*args):
        raise OSError("disk error")

    monkeypatch.setattr("app.index.os.replace", fail)
    assert client.delete(DOCS + "/" + row["id"]).status_code == 500
    wait(client, upload(client, word("差旅制度")).json()["id"], "failed")
    assert cfg.faiss_index_path.read_bytes() == old
    assert not cfg.faiss_index_path.with_suffix(".tmp").exists()
    assert search(client)[0]["source"]["document_id"] == row["id"]
    assert search(client, "差旅") == []


def test_failed_embedding_and_retry(client, setup):
    cfg, stub = setup
    old = cfg.faiss_index_path.read_bytes()
    stub.fail = True
    uid = upload(client, word("年假规则")).json()["id"]
    row = wait(client, uid, "failed")
    assert row["chunk_count"] == 0 and "never" not in row["error_message"]
    assert cfg.faiss_index_path.read_bytes() == old and search(client) == []
    stub.fail = False
    assert client.post(DOCS + "/" + uid + "/retry").status_code == 202
    assert wait(client, uid)["chunk_count"] == 1
    assert search(client)
