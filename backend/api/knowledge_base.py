"""知识库管理 API。"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Document, KnowledgeBase
from backend.schemas.common import KnowledgeBaseCreate, KnowledgeBaseOut
from backend.services import vector_store
from backend.services.rag_service import knowledge_base_stats

router = APIRouter(prefix="/api/knowledge-bases", tags=["knowledge-bases"])


@router.get("", response_model=list[KnowledgeBaseOut])
def list_knowledge_bases(db: Session = Depends(get_db)):
    kbs = db.query(KnowledgeBase).all()
    return [
        KnowledgeBaseOut(
            id=kb.id,
            name=kb.name,
            description=kb.description,
            chunk_size=kb.chunk_size,
            chunk_overlap=kb.chunk_overlap,
            document_count=db.query(Document).filter(Document.knowledge_base_id == kb.id).count(),
            chunk_count=sum(c for (c,) in db.query(Document.chunk_count).filter(Document.knowledge_base_id == kb.id).all()),
            created_at=kb.created_at,
        )
        for kb in kbs
    ]


@router.post("", response_model=KnowledgeBaseOut)
def create_knowledge_base(payload: KnowledgeBaseCreate, db: Session = Depends(get_db)):
    kb = KnowledgeBase(
        id=f"kb_{uuid.uuid4().hex[:16]}",
        name=payload.name,
        description=payload.description,
        chunk_size=payload.chunk_size,
        chunk_overlap=min(payload.chunk_overlap, payload.chunk_size - 100),
    )
    db.add(kb)
    db.commit()
    return KnowledgeBaseOut(
        id=kb.id, name=kb.name, description=kb.description,
        chunk_size=kb.chunk_size, chunk_overlap=kb.chunk_overlap,
        document_count=0, chunk_count=0, created_at=kb.created_at,
    )


@router.get("/{kb_id}/stats")
def get_kb_stats(kb_id: str, db: Session = Depends(get_db)):
    try:
        return knowledge_base_stats(db, kb_id)
    except Exception as exc:
        raise HTTPException(404, str(exc))


@router.delete("/{kb_id}")
def delete_knowledge_base(kb_id: str, db: Session = Depends(get_db)):
    kb = db.get(KnowledgeBase, kb_id)
    if kb is None:
        raise HTTPException(404, "知识库不存在")
    import os
    for doc in list(kb.documents):
        try:
            if os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except OSError:
            pass
    db.delete(kb)
    db.commit()
    # 清理向量集合（Collection 随删除文档记录后重建为空）
    try:
        vector_store.drop_store(kb_id)
    except Exception:
        pass
    return {"ok": True}
