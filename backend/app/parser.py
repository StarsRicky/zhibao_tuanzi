from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document

from .config import Problem


@dataclass(frozen=True)
class Passage:
    text: str
    page_number: int | None = None
    paragraph_number: int | None = None
    section: str | None = None


def pdf_pages(path):
    with pymupdf.open(path) as pdf:
        if not pdf.is_pdf:
            raise Problem("文件内容不是 PDF")
        if pdf.needs_pass:
            raise Problem("PDF 已加密，请先解除密码保护")
        if len(pdf) > 1000:
            raise Problem("PDF 超过 1000 页，请拆分后上传")
        for i, page in enumerate(pdf, 1):
            yield Passage(page.get_text("text", sort=True).strip(), page_number=i)


def word_paragraphs(path):
    with ZipFile(path) as archive:
        if sum(f.file_size for f in archive.infolist()) > 32 * 1024**2:
            raise Problem("Word 解压后体积过大，请拆分后上传")
    section = None
    for i, paragraph in enumerate(Document(path).paragraphs, 1):
        text = paragraph.text.strip()
        if text and paragraph.style.name.startswith(("Heading", "Title", "标题")):
            section = text[:150]
        yield Passage(text, paragraph_number=i, section=section)


def parse(path: Path) -> list[Passage]:
    pdf = path.suffix == ".pdf"
    blocks = []
    chars = 0
    try:
        for block in pdf_pages(path) if pdf else word_paragraphs(path):
            if block.text:
                chars += len(block.text)
                if chars > 1_000_000 or len(blocks) >= 5000:
                    raise Problem("文档文本过多，请拆分后上传")
                blocks.append(block)
    except Problem:
        raise
    except Exception:
        raise Problem("文件损坏或格式不符，无法解析，请检查后重新上传") from None
    if not blocks:
        raise Problem(
            "PDF 没有可提取的文字，暂不支持扫描件 OCR"
            if pdf
            else "Word 没有可提取的正文段落"
        )
    return blocks
