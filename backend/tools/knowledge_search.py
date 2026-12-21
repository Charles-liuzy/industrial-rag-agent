"""Tool 1: knowledge_base_search —— 在指定知识库中检索相关技术文档。"""
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from backend.services.rag_service import search_knowledge_base


class KnowledgeSearchInput(BaseModel):
    query: str = Field(description="检索关键词或自然语言问题，例如 'PLC 通讯故障的原因'")
    knowledge_base_id: str = Field(description="知识库 ID")
    top_k: int = Field(default=5, description="返回的最相关片段数量")
    search_type: str = Field(default="similarity", description="similarity 或 mmr")


def format_hits(hits, max_chars: int = 800) -> str:
    lines = []
    for i, h in enumerate(hits, 1):
        content = h.content.replace("\n", " ")[:max_chars]
        lines.append(
            f"[{i}] 来源: {h.source} | 第{h.page}页 | 相似度: {h.score:.3f}\n{content}"
        )
    return "\n\n".join(lines) if lines else "未检索到相关内容。"


@tool("knowledge_base_search", args_schema=KnowledgeSearchInput, description=(
    "在指定的工业知识库中搜索相关技术文档片段。"
    "当用户的问题涉及其上传的设备手册、PLC 文档、维修手册等内容时必须使用此工具。"
    "返回文本片段、文档名称、PDF 页码和相似度分数。"
))
def knowledge_base_search(query: str, knowledge_base_id: str, top_k: int = 5, search_type: str = "similarity") -> str:
    try:
        hits = search_knowledge_base(
            kb_id=knowledge_base_id,
            query=query,
            top_k=max(1, min(top_k, 10)),
            search_type="mmr" if search_type == "mmr" else "similarity",
        )
        if not hits:
            return "知识库中未找到与该问题相关的内容，请告知用户知识库缺少相关信息，不要编造。"
        return format_hits(hits)
    except Exception as exc:
        return f"知识库检索失败: {type(exc).__name__}: {exc}"
