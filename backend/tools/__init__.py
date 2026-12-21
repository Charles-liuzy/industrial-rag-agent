"""构建与请求绑定的 Agent 工具集。

默认 knowledge_base_id 通过闭包注入当前会话的知识库，
模型仍可在参数中显式覆盖。
"""
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from backend.services.rag_service import search_knowledge_base
from backend.services.collectors import add_source, add_tool_call
from backend.tools.calculator import safe_calculate
from backend.tools.knowledge_search import format_hits


def _make_knowledge_search(kb_id: str) -> StructuredTool:
    class In(BaseModel):
        query: str = Field(description="检索关键词或自然语言问题")
        knowledge_base_id: str = Field(default=kb_id)
        top_k: int = Field(default=5)
        search_type: str = Field(default="similarity")

    def _run(query: str, knowledge_base_id: str, top_k: int, search_type: str) -> str:
        hits = search_knowledge_base(
            knowledge_base_id, query,
            top_k=max(1, min(top_k, 10)),
            search_type="mmr" if search_type == "mmr" else "similarity",
        )
        for h in hits:
            add_source({"source": h.source, "page": h.page, "chunk_id": h.chunk_id,
                        "score": h.score, "content": h.content})
        if not hits:
            return "知识库中未找到与该问题相关的内容，请告知用户知识库缺少相关信息，不要编造。"
        return format_hits(hits)

    return StructuredTool.from_function(
        name="knowledge_base_search",
        description=(
            "在工业知识库中搜索用户上传的技术文档片段（设备说明书、PLC 手册、维修手册等）。"
            "问题涉及已上传文档内容时必须调用。返回片段、文档名、页码、相似度。"
        ),
        args_schema=In,
        func=_run,
    )


def _make_document_search(kb_id: str) -> StructuredTool:
    class In(BaseModel):
        query: str = Field(description="关键词或技术概念")
        knowledge_base_id: str = Field(default=kb_id)
        document_id: str = Field(description="文档 ID")
        top_k: int = Field(default=5)

    def _run(query: str, knowledge_base_id: str, document_id: str, top_k: int) -> str:
        from backend.services import vector_store
        results = vector_store.similarity_search(
            knowledge_base_id, query, top_k=max(1, min(top_k, 10)),
            filter={"document_id": document_id},
        )
        for doc, score in results:
            add_source({"source": doc.metadata.get("source", ""),
                        "page": doc.metadata.get("page", 0),
                        "chunk_id": doc.metadata.get("chunk_id", ""),
                        "score": round(1 - score, 4), "content": doc.page_content})
        if not results:
            return "该文档中未找到相关内容。"
        return format_hits([
            type("H", (), {"content": d.page_content, "source": d.metadata.get("source", ""),
                           "page": d.metadata.get("page", 0), "score": round(1 - s, 4)})()
            for d, s in results
        ])

    return StructuredTool.from_function(
        name="document_search",
        description="在指定的一份 PDF 文档内搜索关键词或技术概念（语义匹配），返回片段、页码、相似度。",
        args_schema=In,
        func=_run,
    )


def _make_document_summary(kb_id: str) -> StructuredTool:
    class In(BaseModel):
        knowledge_base_id: str = Field(default=kb_id)
        document_id: str = Field(default="", description="留空则摘要整个知识库")
        max_chunks: int = Field(default=8)

    def _run(knowledge_base_id: str, document_id: str, max_chunks: int) -> str:
        from backend.services import vector_store
        store = vector_store.get_store(knowledge_base_id)
        kwargs: dict = {"k": max(1, min(max_chunks, 15))}
        if document_id:
            kwargs["filter"] = {"document_id": document_id}
        results = store.similarity_search_with_score("文档主要内容 概述 技术参数 结构", **kwargs)
        if not results:
            return "该范围中没有可用的向量内容，可能尚未完成向量化。"
        for doc, score in results:
            add_source({"source": doc.metadata.get("source", ""),
                        "page": doc.metadata.get("page", 0),
                        "chunk_id": doc.metadata.get("chunk_id", ""),
                        "score": round(1 - score, 4), "content": doc.page_content})
        return "以下为代表性内容片段，请据此归纳：\n" + format_hits([
            type("H", (), {"content": d.page_content, "source": d.metadata.get("source", ""),
                           "page": d.metadata.get("page", 0), "score": round(1 - s, 4)})()
            for d, s in results
        ], max_chars=600)

    return StructuredTool.from_function(
        name="document_summary",
        description="提取指定文档或整个知识库的代表性内容片段，供生成内容概要使用。",
        args_schema=In,
        func=_run,
    )


def _make_kb_stats(kb_id: str) -> StructuredTool:
    class In(BaseModel):
        knowledge_base_id: str = Field(default=kb_id)

    def _run(knowledge_base_id: str) -> str:
        from backend.database.db import SessionLocal
        from backend.services.rag_service import knowledge_base_stats as _kb_stats
        db = SessionLocal()
        try:
            s = _kb_stats(db, knowledge_base_id)
            return (
                f"知识库: {s['name']} | 文档数: {s['document_count']}"
                f"（完成{s['completed_documents']}/失败{s['failed_documents']}/待OCR{s['needs_ocr_documents']}）"
                f" | Chunk: {s['chunk_count']} | 向量: {s['vector_count']}"
            )
        except Exception as exc:
            return f"查询统计失败: {type(exc).__name__}: {exc}"
        finally:
            db.close()

    return StructuredTool.from_function(
        name="knowledge_base_stats",
        description="查询知识库统计信息（文档数、Chunk 数、向量化状态）。用户问知识库有什么资料时使用。",
        args_schema=In,
        func=_run,
    )


class CalculatorIn(BaseModel):
    expression: str = Field(description="数学表达式，支持 + - * / ** 括号 sqrt/sin/cos/log/abs")


def _calc_run(expression: str) -> str:
    try:
        result = safe_calculate(expression)
        return f"计算结果: {result:.6g}（表达式: {expression}）"
    except Exception as exc:
        return f"计算失败: {exc}"


def build_tools(knowledge_base_id: str | None) -> list:
    """构建绑定当前知识库的完整工具集。无知识库时仅提供计算器。"""
    tools = []
    if knowledge_base_id:
        tools.extend([
            _make_knowledge_search(knowledge_base_id),
            _make_document_search(knowledge_base_id),
            _make_document_summary(knowledge_base_id),
            _make_kb_stats(knowledge_base_id),
        ])
    tools.append(StructuredTool.from_function(
        name="calculate_tool",
        description=(
            "执行基础数学/工程计算（功率、电流、电压、单位换算、基础工程公式）。"
            "需要数值计算时必须使用，禁止心算。表达式如 (380*16*sqrt(3)*0.9)/1000。"
        ),
        args_schema=CalculatorIn,
        func=_calc_run,
    ))
    return tools
