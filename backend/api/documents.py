"""PDF 文档管理 API：上传（同步向量化）、列表、删除、重建索引。"""
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.database.db import get_db
from backend.database.models import Document, KnowledgeBase
from backend.schemas.common import DocumentOut
from backend.services.pdf_parser import is_pdf
from backend.services.rag_service import (
    RAGServiceError,
    delete_document_data,
    ingest_document,
    rebuild_index,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["documents"])

ALLOWED_SUFFIX = {".pdf"}


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile,
    knowledge_base_id: str,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    kb = db.get(KnowledgeBase, knowledge_base_id)
    if kb is None:
        raise HTTPException(404, "知识库不存在")

    filename = Path(file.filename or "unnamed.pdf").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIX:
        raise HTTPException(400, "仅支持 PDF 文件")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(413, f"文件超过大小限制（{settings.max_upload_mb}MB）")
    if len(content) < 100:
        raise HTTPException(400, "文件内容异常（过小），疑似损坏文件")

    doc_id = f"doc_{uuid.uuid4().hex[:16]}"
    safe_name = f"{doc_id}.pdf"
    file_path = settings.upload_dir / safe_name
    file_path.write_bytes(content)

    if not is_pdf(str(file_path)):
        file_path.unlink(missing_ok=True)
        raise HTTPException(400, "文件不是有效的 PDF（魔数校验失败）")

    doc = Document(
        id=doc_id,
        knowledge_base_id=knowledge_base_id,
        filename=filename,
        file_path=str(file_path),
        file_size=len(content),
        status="pending",
    )
    db.add(doc)
    db.commit()

    try:
        doc = ingest_document(db, doc, kb)
    except RAGServiceError:
        # 状态已写入 doc，返回当前状态供前端展示（needs_ocr / failed）
        db.refresh(doc)
        return DocumentOut.model_validate(doc)

    return DocumentOut.model_validate(doc)


@router.get("", response_model=list[DocumentOut])
def list_documents(knowledge_base_id: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Document)
    if knowledge_base_id:
        query = query.filter(Document.knowledge_base_id == knowledge_base_id)
    return [DocumentOut.model_validate(d) for d in query.order_by(Document.created_at.desc()).all()]


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(404, "文档不存在")
    delete_document_data(db, doc)
    return {"ok": True}


@router.post("/{document_id}/reindex", response_model=DocumentOut)
def reindex_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(404, "文档不存在")
    kb = db.get(KnowledgeBase, doc.knowledge_base_id)
    try:
        doc = rebuild_index(db, doc, kb)
    except RAGServiceError:
        db.refresh(doc)
    return DocumentOut.model_validate(doc)
