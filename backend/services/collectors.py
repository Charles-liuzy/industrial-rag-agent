"""请求级数据收集器（基于 contextvars），用于把工具内部的检索结果带到 SSE 层。"""
import contextvars
from typing import Any

# 当前请求收集到的来源引用列表
current_sources: contextvars.ContextVar[list[dict[str, Any]]] = contextvars.ContextVar(
    "current_sources", default=[]
)

# 当前请求的工具调用记录（名称、入参摘要、结果摘要）
current_tool_calls: contextvars.ContextVar[list[dict[str, Any]]] = contextvars.ContextVar(
    "current_tool_calls", default=[]
)


def reset_collectors() -> tuple[contextvars.Token, contextvars.Token]:
    t1 = current_sources.set([])
    t2 = current_tool_calls.set([])
    return t1, t2


def restore_collectors(tokens: tuple[contextvars.Token, contextvars.Token]) -> None:
    current_sources.reset(tokens[0])
    current_tool_calls.reset(tokens[1])


def add_source(source: dict[str, Any]) -> None:
    sources = current_sources.get()
    # 按 chunk_id 去重
    if not any(s.get("chunk_id") == source.get("chunk_id") for s in sources):
        sources.append(source)


def add_tool_call(record: dict[str, Any]) -> None:
    current_tool_calls.get().append(record)
