"""Tool 4: knowledge_base_stats —— 查询知识库统计信息。"""
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from backend.database.db import SessionLocal
from backend.services.rag_service import knowledge_base_stats as _kb_stats


class KnowledgeStatsInput(BaseModel):
    knowledge_base_id: str = Field(description="知识库 ID")


@tool("knowledge_base_stats", args_schema=KnowledgeStatsInput, description=(
    "查询指定知识库的统计信息：文档数量、Chunk 数量、名称、各文档解析/向量化状态。"
    "当用户询问知识库中有哪些资料、是否已准备好、上传了多少文档时使用。"
))
def knowledge_base_stats(query: str = "", knowledge_base_id: str = "") -> str:
    kb_id = knowledge_base_id.strip()
    if not kb_id:
        return "缺少 knowledge_base_id 参数"
    db = SessionLocal()
    try:
        stats = _kb_stats(db, kb_id)
        return (
            f"知识库: {stats['name']} (ID: {stats['knowledge_base_id']})\n"
            f"文档数量: {stats['document_count']}（完成: {stats['completed_documents']}，"
            f"失败: {stats['failed_documents']}，待OCR: {stats['needs_ocr_documents']}）\n"
            f"Chunk 总数: {stats['chunk_count']}，向量总数: {stats['vector_count']}\n"
            f"Embedding 模型已加载: {'是' if stats['embedding_loaded'] else '否'}"
        )
    except Exception as exc:
        return f"查询统计失败: {type(exc).__name__}: {exc}"
    finally:
        db.close()
