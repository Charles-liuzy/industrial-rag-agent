"""Agent 对话 API（SSE 流式）。"""
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from backend.schemas.common import ChatRequest
from backend.services.agent_service import stream_agent_chat

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat")
async def agent_chat(payload: ChatRequest):
    generator = stream_agent_chat(
        message=payload.message,
        conversation_id=payload.conversation_id,
        model_config_id=payload.model_config_id,
        knowledge_base_id=payload.knowledge_base_id,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
