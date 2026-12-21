"""对话历史 API。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import Conversation, Message

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("")
def list_conversations(db: Session = Depends(get_db)):
    rows = db.query(Conversation).order_by(Conversation.created_at.desc()).limit(100).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "model_config_id": c.model_config_id,
            "knowledge_base_id": c.knowledge_base_id,
            "created_at": c.created_at.isoformat(),
            "message_count": len(c.messages),
        }
        for c in rows
    ]


@router.get("/{conversation_id}")
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(404, "对话不存在")
    return {
        "id": conv.id,
        "title": conv.title,
        "model_config_id": conv.model_config_id,
        "knowledge_base_id": conv.knowledge_base_id,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "tool_calls": m.tool_calls or [],
                "sources": m.sources or [],
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
    }


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(404, "对话不存在")
    db.delete(conv)
    db.commit()
    return {"ok": True}


@router.patch("/{conversation_id}")
def rename_conversation(conversation_id: str, title: dict, db: Session = Depends(get_db)):
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(404, "对话不存在")
    conv.title = str(title.get("title", conv.title))[:200]
    db.commit()
    return {"ok": True}
