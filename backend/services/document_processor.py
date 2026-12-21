"""文档处理管线：解析 -> 中文切片 -> 生成 LangChain Document。

每个 Chunk 的 metadata 包含：
source / page / chunk_id / knowledge_base_id / document_id
"""
import logging
import uuid
from typing import Iterator

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.services.pdf_parser import ParsedDocument

logger = logging.getLogger(__name__)

# 针对中文工业文档优化的分隔符序列：先按大段落，再按句子，保护标题与编号
SEPARATORS = [
    "\n\n",
    "\n",
    "。",
    "；",
    "！",
    "？",
    "，",
    "、",
    " ",
    "",
]


def get_splitter(chunk_size: int = 800, chunk_overlap: int = 120) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=SEPARATORS,
        length_function=len,
        is_separator_regex=False,
    )


def split_parsed_document(
    parsed: ParsedDocument,
    knowledge_base_id: str,
    document_id: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> Iterator[Document]:
    """将解析结果按页切片为带完整 metadata 的 LangChain Document。"""
    splitter = get_splitter(chunk_size, chunk_overlap)
    for page in parsed.pages:
        if not page.text:
            continue
        chunks = splitter.split_text(page.text)
        for idx, chunk in enumerate(chunks):
            chunk = chunk.strip()
            if not chunk:
                continue
            yield Document(
                page_content=chunk,
                metadata={
                    "source": parsed.filename,
                    "page": page.page,
                    "chunk_index": idx,
                    "chunk_id": f"{document_id}_p{page.page}_c{idx}_{uuid.uuid4().hex[:8]}",
                    "knowledge_base_id": knowledge_base_id,
                    "document_id": document_id,
                },
            )


def summarize_metadata(parsed: ParsedDocument) -> dict:
    """从文档提取基础元数据（标题、前若干字符预览）。"""
    preview = ""
    for page in parsed.pages:
        if page.text:
            preview = page.text[:300]
            break
    return {
        **parsed.metadata,
        "page_count": parsed.page_count,
        "total_chars": parsed.total_chars,
        "preview": preview,
    }
