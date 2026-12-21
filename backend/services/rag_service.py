"""RAG 服务：文档入库（解析->切片->向量化->存储）与检索编排。"""
import logging
import os
from typing import Any

from sqlalchemy.orm import Session

from backend.database.models import Document, KnowledgeBase
from backend.schemas.common import SourceReference
from backend.services import vector_store
from backend.services.document_processor import split_parsed_document, summarize_metadata
from backend.services.embedding_service import get_embedding_service
from backend.services.pdf_parser import parse_pdf

logger = logging.getLogger(__name__)


class RAGServiceError(Exception):
    pass


def ingest_document(db: Session, doc: Document, kb: KnowledgeBase) -> Document:
    """完整处理一个已上传的 PDF：解析 -> 切片 -> 向量化 -> 入库。

    失败时更新文档状态并抛出异常，绝不静默产生空知识库。
    """
    doc.status = "parsing"
    db.commit()

    try:
        parsed = parse_pdf(doc.file_path, doc.filename)
    except ValueError as exc:
        doc.status = "failed"
        doc.error_message = str(exc)
        db.commit()
        raise RAGServiceError(str(exc)) from exc

    doc.page_count = parsed.page_count
    doc.meta_info = summarize_metadata(parsed)

    if parsed.needs_ocr or parsed.total_chars == 0:
        doc.status = "needs_ocr"
        doc.error_message = "该 PDF 文本内容过少，疑似扫描版，需要 OCR 处理（OCR 接口已预留）"
        db.commit()
        raise RAGServiceError(doc.error_message)

    doc.status = "embedding"
    db.commit()

    try:
        # 确保 Embedding 模型已加载
        embedding = get_embedding_service()
        embedding.load()

        chunks = list(
            split_parsed_document(
                parsed,
                knowledge_base_id=kb.id,
                document_id=doc.id,
                chunk_size=kb.chunk_size,
                chunk_overlap=kb.chunk_overlap,
            )
        )
        if not chunks:
            doc.status = "failed"
            doc.error_message = "未能从文档中提取到有效文本块"
            db.commit()
            raise RAGServiceError(doc.error_message)

        vector_store.add_documents(kb.id, chunks)
        doc.chunk_count = len(chunks)
        doc.status = "completed"
        doc.error_message = ""
        db.commit()
        logger.info("文档入库完成 %s: %d chunks", doc.filename, len(chunks))
        return doc
    except RAGServiceError:
        raise
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = f"向量化失败: {exc}"
        db.commit()
        logger.exception("文档向量化失败 %s", doc.filename)
        raise RAGServiceError(doc.error_message) from exc


def delete_document_data(db: Session, doc: Document) -> None:
    """删除文档：向量 + 磁盘文件 + 数据库记录。"""
    try:
        vector_store.delete_document_vectors(doc.knowledge_base_id, doc.id)
    except Exception as exc:
        logger.error("删除向量失败（继续删除文件与记录）: %s", exc)

    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except OSError as exc:
        logger.error("删除文件失败 %s: %s", doc.file_path, exc)

    db.delete(doc)
    db.commit()


def rebuild_index(db: Session, doc: Document, kb: KnowledgeBase) -> Document:
    """重新构建单个文档索引：先删旧向量，再重新入库。"""
    try:
        vector_store.delete_document_vectors(kb.id, doc.id)
    except Exception:
        logger.warning("重建索引时清理旧向量失败，继续重建")
    doc.chunk_count = 0
    db.commit()
    return ingest_document(db, doc, kb)


def search_knowledge_base(
    kb_id: str,
    query: str,
    top_k: int = 5,
    similarity_threshold: float = 0.0,
    search_type: str = "similarity",
    filter: dict[str, Any] | None = None,
) -> list[SourceReference]:
    """对外检索接口，返回带分数与来源的引用列表。"""
    if search_type == "mmr":
        docs = vector_store.mmr_search(kb_id, query, top_k=top_k, filter=filter)
        return [
            SourceReference(
                source=d.metadata.get("source", ""),
                page=d.metadata.get("page", 0),
                chunk_id=d.metadata.get("chunk_id", ""),
                score=0.0,
                content=d.page_content,
            )
            for d in docs
        ]

    results = vector_store.similarity_search(
        kb_id, query, top_k=top_k, score_threshold=similarity_threshold, filter=filter
    )
    return [
        SourceReference(
            source=doc.metadata.get("source", ""),
            page=doc.metadata.get("page", 0),
            chunk_id=doc.metadata.get("chunk_id", ""),
            score=round(1 - score, 4),
            content=doc.page_content,
        )
        for doc, score in results
    ]


def knowledge_base_stats(db: Session, kb_id: str) -> dict:
    kb = db.get(KnowledgeBase, kb_id)
    if kb is None:
        raise RAGServiceError(f"知识库不存在: {kb_id}")
    docs = db.query(Document).filter(Document.knowledge_base_id == kb_id).all()
    return {
        "knowledge_base_id": kb.id,
        "name": kb.name,
        "document_count": len(docs),
        "chunk_count": sum(d.chunk_count for d in docs),
        "completed_documents": sum(1 for d in docs if d.status == "completed"),
        "failed_documents": sum(1 for d in docs if d.status == "failed"),
        "needs_ocr_documents": sum(1 for d in docs if d.status == "needs_ocr"),
        "embedding_loaded": get_embedding_service().is_loaded,
        "vector_count": vector_store.count_documents(kb_id),
    }
