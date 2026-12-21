"""Tool 3: document_search —— 在指定文档内搜索关键词/技术概念。"""
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from backend.services import vector_store
from backend.tools.knowledge_search import format_hits


class DocumentSearchInput(BaseModel):
    query: str = Field(description="要搜索的关键词或技术概念，例如 '额定电流'")
    knowledge_base_id: str = Field(description="知识库 ID")
    document_id: str = Field(description="文档 ID，用于限定搜索范围")
    top_k: int = Field(default=5, description="返回片段数量")


@tool("document_search", args_schema=DocumentSearchInput, description=(
    "在指定的一份 PDF 文档中搜索关键词或技术概念（通过向量语义匹配，非纯字面匹配）。"
    "当用户明确指向某份文档、或需要在特定手册中查找参数时使用。"
    "返回片段、页码与相似度。"
))
def document_search(query: str, knowledge_base_id: str, document_id: str, top_k: int = 5) -> str:
    try:
        results = vector_store.similarity_search(
            knowledge_base_id,
            query,
            top_k=max(1, min(top_k, 10)),
            filter={"document_id": document_id},
        )
        hits = [
            type("H", (), {
                "content": doc.page_content,
                "source": doc.metadata.get("source", ""),
                "page": doc.metadata.get("page", 0),
                "score": round(1 - score, 4),
            })()
            for doc, score in results
        ]
        if not hits:
            return "该文档中未找到相关内容。"
        return format_hits(hits)
    except Exception as exc:
        return f"文档搜索失败: {type(exc).__name__}: {exc}"
