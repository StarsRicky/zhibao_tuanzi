from dataclasses import asdict
from uuid import NAMESPACE_URL, uuid5

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import Problem, Settings
from .parser import Passage


def split(blocks: list[Passage], doc_id: str, settings: Settings):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""],
        keep_separator="end",
    )
    chunks = []
    for block in blocks:
        metadata = asdict(block)
        text = metadata.pop("text")
        if block.section == text:  # carry the heading with its body
            continue
        for part in splitter.split_text(text):
            if sum(char.isalnum() for char in part) < 3:
                continue
            key = f"{doc_id}/{block.page_number}/{block.paragraph_number}/{len(chunks)}/{part}"
            chunks.append(
                dict(
                    metadata,
                    document_id=doc_id,
                    chunk_id=uuid5(NAMESPACE_URL, key).hex,
                    content=part,
                )
            )
            if len(chunks) > 2000:
                raise Problem("文档超过 2000 个片段，请拆分后上传")
    if not chunks:
        raise Problem("没有足够的有效正文可用于检索")
    return chunks
