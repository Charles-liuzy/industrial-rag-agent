"""统一的 LLM Factory。

通过统一接口适配所有模型提供商（均为 OpenAI 兼容协议或提供兼容端点），
避免在 Agent 代码中出现大量 if/else。

提供商默认 Base URL：
- openai:         https://api.openai.com/v1
- openai_compatible: 用户自定义
- deepseek:       https://api.deepseek.com/v1
- qwen (通义千问): https://dashscope.aliyuncs.com/compatible-mode/v1
- zhipu (智谱):    https://open.bigmodel.cn/api/paas/v4
- ollama:         http://localhost:11434/v1
- custom:         用户完全自定义
"""
import logging
import time
from typing import Any

from backend.core.config import get_settings
from backend.core.security import decrypt_api_key
from backend.database.db import SessionLocal
from backend.database.models import LLMModelConfig

logger = logging.getLogger(__name__)

PROVIDER_DEFAULTS: dict[str, dict[str, Any]] = {
    "openai": {"base_url": "https://api.openai.com/v1", "needs_key": True},
    "openai_compatible": {"base_url": "", "needs_key": True},
    "deepseek": {"base_url": "https://api.deepseek.com/v1", "needs_key": True},
    "qwen": {"base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "needs_key": True},
    "zhipu": {"base_url": "https://open.bigmodel.cn/api/paas/v4", "needs_key": True},
    "ollama": {"base_url": "http://localhost:11434/v1", "needs_key": False},
    "custom": {"base_url": "", "needs_key": True},
}


class LLMFactoryError(Exception):
    pass


def resolve_base_url(provider: str, base_url: str) -> str:
    if base_url:
        return base_url.rstrip("/")
    return PROVIDER_DEFAULTS.get(provider, {}).get("base_url", "")


def create_llm(config: LLMModelConfig, streaming: bool = False):
    """根据数据库中的模型配置创建 LangChain ChatOpenAI 实例。"""
    from langchain_openai import ChatOpenAI

    settings = get_settings()
    base_url = resolve_base_url(config.provider, config.base_url)
    if not base_url:
        raise LLMFactoryError(f"提供商 {config.provider} 未配置 Base URL")

    api_key = decrypt_api_key(config.api_key_encrypted)
    needs_key = PROVIDER_DEFAULTS.get(config.provider, {}).get("needs_key", True)
    if needs_key and not api_key:
        raise LLMFactoryError(f"模型「{config.name}」未配置 API Key")

    return ChatOpenAI(
        model=config.model_name,
        api_key=api_key or "ollama",  # Ollama 等本地服务可忽略 key
        base_url=base_url,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        timeout=config.timeout or settings.llm_request_timeout,
        max_retries=settings.llm_max_retries,
        streaming=streaming,
    )


def get_default_config() -> LLMModelConfig | None:
    db = SessionLocal()
    try:
        return db.query(LLMModelConfig).filter(LLMModelConfig.is_default.is_(True)).first()
    finally:
        db.close()


def get_config_by_id(model_config_id: str) -> LLMModelConfig | None:
    db = SessionLocal()
    try:
        return db.get(LLMModelConfig, model_config_id)
    finally:
        db.close()


def create_llm_by_id(model_config_id: str, streaming: bool = False):
    config = get_config_by_id(model_config_id)
    if config is None:
        raise LLMFactoryError(f"模型配置不存在: {model_config_id}")
    return create_llm(config, streaming=streaming)


def test_connection(config: LLMModelConfig) -> dict:
    """测试模型 API 连通性：发送最小 chat 请求，返回 ok/latency/message。

    绝不打印或返回 API Key。
    """
    start = time.time()
    try:
        llm = create_llm(config, streaming=False)
        response = llm.invoke([{"role": "user", "content": "ping"}])
        latency = int((time.time() - start) * 1000)
        content = (response.content or "").strip() if hasattr(response, "content") else ""
        return {"ok": True, "latency_ms": latency, "message": content[:100] or "连接成功"}
    except Exception as exc:
        latency = int((time.time() - start) * 1000)
        msg = str(exc)
        # 防御：确保错误信息中不回显密钥
        api_key = decrypt_api_key(config.api_key_encrypted)
        if api_key:
            msg = msg.replace(api_key, "****")
        logger.warning("模型连接测试失败 %s: %s", config.name, type(exc).__name__)
        return {"ok": False, "latency_ms": latency, "message": msg[:300]}
