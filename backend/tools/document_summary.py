"""Tool 2: document_summary —— 对指定文档或知识库内容做摘要。"""
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class DocumentSummaryInput(BaseModel):
    knowledge_base_id: str = Field(description="知识库 ID")
    document_id: str = Field(default="", description="可选：文档 ID，留空则摘要整个知识库")
    max_chunks: int = Field(default=8, description="参与摘要的最大片段数")


@tool("document_summary", args_schema=DocumentSummaryInput, description=(
    "提取指定 PDF 文档（或整个知识库）中最有代表性的内容片段并汇总，"
    "供你据此向用户提供文档内容概要。返回片段、来源与页码。"
))
def document_summary(knowledge_base_id: str, document_id: str = "", max_chunks: int = 8) -> str:
    from backend.services import vector_store
    from backend.tools.knowledge_search import format_hits

    try:
        store = vector_store.get_store(knowledge_base_id)
        kwargs: dict = {"k": max(1, min(max_chunks, 15))}
        if document_id:
            kwargs["filter"] = {"document_id": document_id}
        # 用宽泛查询取回代表性片段（摘要不需要针对具体问题）
        results = store.similarity_search_with_score("文档主要内容 概述 技术参数 结构", **kwargs)
        if not results and document_id:
            results = store.similarity_search_with_score("设备 说明 参数 操作", **kwargs)
        if not results:
            return "该范围（文档或知识库）中没有可用的向量内容，可能尚未完成向量化。"
        hits = [
            type("H", (), {
                "content": doc.page_content,
                "source": doc.metadata.get("source", ""),
                "page": doc.metadata.get("page", 0),
                "score": round(1 - score, 4),
            })()
            for doc, score in results
        ]
        header = "以下为该文档/知识库的代表性内容片段，请据此进行归纳：\n"
        return header + format_hits(hits, max_chars=600)
    except Exception as exc:
        return f"摘要提取失败: {type(exc).__name__}: {exc}"
