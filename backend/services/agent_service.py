"""Agent 服务：LangChain Tool Calling Agent 编排与 SSE 事件流。

事件类型：message_start / agent_thinking / tool_start / tool_result /
message_chunk / source_reference / message_end / error
"""
import json
import logging
import uuid
from typing import Any, AsyncGenerator

from backend.core.config import get_settings
from backend.database.db import SessionLocal
from backend.database.models import Conversation, Message
from backend.services import collectors
from backend.services.llm_factory import LLMFactoryError, create_llm
from backend.tools import build_tools

logger = logging.getLogger(__name__)

SYSTEM_TEMPLATE = """你是一名工业技术智能助手（Industrial RAG Agent），通过工具调用回答用户问题。

【工作规则】
1. 用户问题涉及其上传的文档（设备说明书、PLC 手册、维修手册、工艺规范等）时，必须调用 knowledge_base_search 检索，禁止凭记忆编造工业参数、设备规格或技术结论。
2. 需要数值计算（功率、电流、电压、单位换算等）时，必须调用 calculate_tool，禁止心算。
3. 当用户明确指向某份文档时，使用 document_search；需要了解文档/知识库整体内容时，使用 document_summary 或 knowledge_base_stats。
4. 检索结果不足时，明确告知用户"知识库中未找到相关依据"，并建议上传相关文档，不允许编造。
5. 回答使用中文，工业术语准确，结论清晰可执行。

【引用规则】
- 使用文档内容时，必须在对应表述后标注来源，格式：【来源: 文件名, 第X页】。
- 区分文档原文与你的推理分析；不确定时明确表达不确定性。

【当前上下文】
当前知识库 ID: {kb_id}
"""


def _sse(event: str, data: dict) -> str:
    return f"data: {json.dumps({'event': event, 'data': data}, ensure_ascii=False)}\n\n"


def _load_history(conversation_id: str) -> list:
    db = SessionLocal()
    try:
        rows = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at, Message.id)
            .all()
        )
        from langchain_core.messages import AIMessage, HumanMessage

        history = []
        for m in rows:
            if m.role == "user":
                history.append(HumanMessage(content=m.content))
            elif m.role == "assistant":
                history.append(AIMessage(content=m.content))
        return history[-20:]
    finally:
        db.close()


def save_message(conversation_id: str, role: str, content: str,
                 tool_calls: list | None = None, sources: list | None = None) -> None:
    db = SessionLocal()
    try:
        db.add(Message(
            id=f"msg_{uuid.uuid4().hex[:16]}",
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            sources=sources,
        ))
        db.commit()
    except Exception:
        logger.exception("保存消息失败")
        db.rollback()
    finally:
        db.close()


def get_or_create_conversation(conversation_id: str | None, model_config_id: str | None,
                               knowledge_base_id: str | None) -> Conversation:
    db = SessionLocal()
    try:
        conv = db.get(Conversation, conversation_id) if conversation_id else None
        if conv is None:
            conv = Conversation(
                id=f"conv_{uuid.uuid4().hex[:16]}",
                title="新对话",
                model_config_id=model_config_id,
                knowledge_base_id=knowledge_base_id,
            )
            db.add(conv)
            db.commit()
        return conv
    finally:
        db.close()


async def stream_agent_chat(
    message: str,
    conversation_id: str | None,
    model_config_id: str | None,
    knowledge_base_id: str | None,
) -> AsyncGenerator[str, None]:
    """Agent 对话主流程，产出 SSE 事件字符串。"""
    tokens = collectors.reset_collectors()
    full_text: list[str] = []
    try:
        conv = get_or_create_conversation(conversation_id, model_config_id, knowledge_base_id)
        conv_id = conv.id

        yield _sse("message_start", {"conversation_id": conv_id})

        try:
            llm = create_llm_by_id_safe(model_config_id)
        except LLMFactoryError as exc:
            yield _sse("error", {"message": str(exc)})
            return

        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_classic.agents import AgentExecutor, create_tool_calling_agent

        tools = build_tools(knowledge_base_id)
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_TEMPLATE),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ])
        agent = create_tool_calling_agent(llm, tools, prompt)
        settings = get_settings()
        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            max_iterations=settings.agent_max_iterations,
            return_intermediate_steps=True,
            verbose=False,
        )

        yield _sse("agent_thinking", {"step": "正在分析问题意图"})

        chat_history = _load_history(conv_id) if conversation_id else []
        inputs = {
            "input": message,
            "chat_history": chat_history,
            "kb_id": knowledge_base_id or "无",
        }

        try:
            async for event in executor.astream_events(inputs, version="v2"):
                kind = event.get("event", "")
                if kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    content = getattr(chunk, "content", None)
                    if isinstance(content, str) and content:
                        full_text.append(content)
                        yield _sse("message_chunk", {"delta": content})
                elif kind == "on_tool_start":
                    tool_name = event.get("name", "")
                    tool_input = event["data"].get("input", {})
                    collectors.add_tool_call({"name": tool_name, "input": _safe_input(tool_input), "status": "running"})
                    yield _sse("agent_thinking", {"step": f"正在调用工具 {tool_name}"})
                    yield _sse("tool_start", {"tool": tool_name, "input": _safe_input(tool_input)})
                elif kind == "on_tool_end":
                    tool_name = event.get("name", "")
                    output = event["data"].get("output")
                    output_str = output.content if hasattr(output, "content") else str(output)
                    yield _sse("tool_result", {"tool": tool_name, "output": str(output_str)[:2000]})
                elif kind == "on_chain_end" and event.get("name") == "AgentExecutor":
                    pass  # 最终结果由 output 收集
        except Exception as exc:
            logger.exception("Agent 执行失败")
            if full_text:
                yield _sse("agent_thinking", {"step": "回答生成中断"})
            yield _sse("error", {"message": f"Agent 执行出错: {type(exc).__name__}: {str(exc)[:300]}"})

        answer = "".join(full_text).strip()
        sources = collectors.current_sources.get()

        save_message(conv_id, "user", message)
        save_message(conv_id, "assistant", answer,
                     tool_calls=collectors.current_tool_calls.get(), sources=sources)

        for src in sources:
            yield _sse("source_reference", {"source": src})

        yield _sse("message_end", {
            "conversation_id": conv_id,
            "content": answer,
            "sources": sources,
        })
    finally:
        collectors.restore_collectors(tokens)


def create_llm_by_id_safe(model_config_id: str | None):
    from backend.services.llm_factory import create_llm_by_id, get_default_config

    if model_config_id:
        return create_llm_by_id(model_config_id, streaming=True)
    default = get_default_config()
    if default is None:
        raise LLMFactoryError("尚未配置任何模型，请先在「模型管理」中添加并设置默认模型")
    return create_llm(default, streaming=True)


def _safe_input(tool_input: Any) -> dict:
    """工具入参脱敏后用于日志/前端展示。"""
    try:
        data = dict(tool_input) if isinstance(tool_input, dict) else {"input": str(tool_input)}
    except Exception:
        data = {}
    return data
