"""RAG 检索与系统设置 API。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import SessionLocal, get_db
from backend.database.models import AppSetting, KnowledgeBase
from backend.schemas.common import RAGSearchRequest, RAGSearchResult, SettingsUpdate
from backend.services.embedding_service import get_embedding_service
from backend.services.rag_service import search_knowledge_base

router = APIRouter(prefix="/api", tags=["rag"])


@router.post("/rag/search", response_model=RAGSearchResult)
def rag_search(payload: RAGSearchRequest, db: Session = Depends(get_db)):
    kb = db.get(KnowledgeBase, payload.knowledge_base_id)
    if kb is None:
        raise HTTPException(404, "知识库不存在")
    try:
        results = search_knowledge_base(
            kb_id=payload.knowledge_base_id,
            query=payload.query,
            top_k=payload.top_k,
            similarity_threshold=payload.similarity_threshold,
            search_type=payload.search_type,
            filter=payload.filter,
        )
    except Exception as exc:
        raise HTTPException(500, f"检索失败: {exc}")
    return RAGSearchResult(query=payload.query, results=results)


@router.get("/rag/status")
def rag_status():
    """Embedding 模型与向量库状态（用于知识库 Dashboard）。"""
    emb = get_embedding_service()
    from backend.core.config import get_settings
    settings = get_settings()
    import os
    chroma_size = sum(
        os.path.getsize(os.path.join(root, f))
        for root, _, files in os.walk(settings.chroma_dir)
        for f in files
    ) if settings.chroma_dir.exists() else 0
    return {
        "embedding_model": settings.embedding_model_path,
        "embedding_loaded": emb.is_loaded,
        "device": emb.device if emb.is_loaded else "未加载",
        "chroma_dir": str(settings.chroma_dir),
        "chroma_size_bytes": chroma_size,
    }


_SETTINGS_KEYS = {"chunk_size", "chunk_overlap", "top_k", "similarity_threshold", "embedding_model_path"}


@router.get("/settings")
def get_settings_api():
    db = SessionLocal()
    try:
        rows = db.query(AppSetting).filter(AppSetting.key.in_(_SETTINGS_KEYS)).all()
        return {r.key: r.value for r in rows}
    finally:
        db.close()


@router.put("/settings")
def update_settings_api(payload: SettingsUpdate):
    db = SessionLocal()
    try:
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            if key not in _SETTINGS_KEYS or value is None:
                continue
            row = db.get(AppSetting, key)
            if row is None:
                row = AppSetting(key=key, value=str(value))
                db.add(row)
            else:
                row.value = str(value)
        db.commit()
        return {"ok": True}
    finally:
        db.close()
