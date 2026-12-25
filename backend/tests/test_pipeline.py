from io import BytesIO

import httpx
import numpy as np
import pymupdf
import pytest
from docx import Document

from app.chunking import split
from app.config import Problem, Settings
from app.parser import Passage, parse
from app.providers import Providers, normalize
from app.rag import UNKNOWN, verify


def word(*lines):
    doc = Document()
    doc.add_heading("员工制度", 1)
    doc.add_paragraph()
    for line in lines:
        doc.add_paragraph(line)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()


def test_pdf(tmp_path):
    path = tmp_path / "rules.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.new_page().insert_text((60, 60), "Submit the form on Friday")
        pdf.save(path)
    assert parse(path) == [Passage("Submit the form on Friday", page_number=2)]


def test_scan_and_encryption(tmp_path):
    path = tmp_path / "test.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.save(path)
        with pytest.raises(Problem, match="OCR"):
            parse(path)
        pdf.save(
            path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw="test",
            owner_pw="owner",
        )
        with pytest.raises(Problem, match="加密"):
            parse(path)


def test_word_and_chunks(tmp_path):
    path = tmp_path / "rules.docx"
    path.write_bytes(word("请假前填写申请单。" * 50, "  ", "!"))
    blocks = parse(path)
    assert blocks[1].paragraph_number == 3
    settings = Settings(chunk_size=64, chunk_overlap=12)
    chunks = split(blocks, "x", settings)
    assert len(chunks) > 1 and len({c["chunk_id"] for c in chunks}) == len(chunks)
    assert split(blocks, "x", settings) == chunks
    for c in chunks:
        assert c["section"] == "员工制度" and c["paragraph_number"] == 3
        assert c["page_number"] is None and 0 < len(c["content"].strip()) <= 64


def test_normalize():
    matrix = normalize(np.array([[3, 4], [6, 8]], dtype=np.float32))
    assert np.allclose(matrix, [[0.6, 0.8]] * 2)
    with pytest.raises(ValueError):
        normalize(np.zeros((1, 2)))


def test_retry_batch_dimensions(monkeypatch):
    monkeypatch.setattr("app.providers.time.sleep", lambda delay: None)
    responses = iter(
        [
            httpx.Response(429),
            httpx.Response(200, json={"data": [{"index": 0, "embedding": [1, 2]}]}),
            httpx.Response(200, json={"data": [{"index": 0, "embedding": [1, 2, 3]}]}),
        ]
    )
    cfg = Settings(embedding_batch_size=1, bailian_api_key="mock")
    with httpx.Client(
        transport=httpx.MockTransport(lambda req: next(responses))
    ) as client:
        with pytest.raises(Problem, match="维度"):
            Providers(cfg, client).embed(["a", "b"])


@pytest.mark.parametrize(
    "raw", ["没有引用", "不实来源[0]", "捏造[1][8]", "[1, 2]", "[01]"]
)
def test_bad_citations(raw):
    assert verify(raw, [{"chunk_id": "ok", "source": {}}]) == (UNKNOWN, [])
