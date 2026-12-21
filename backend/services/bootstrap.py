"""启动引导：从 .env 预配置自动导入大语言模型配置。"""
import logging
import uuid

from backend.core.config import get_settings
from backend.core.security import encrypt_api_key
from backend.database.db import SessionLocal
from backend.database.models import LLMModelConfig
from backend.services.llm_factory import PROVIDER_DEFAULTS

logger = logging.getLogger(__name__)


def seed_model_from_env() -> None:
    """若 .env 中配置了 LLM_API_KEY 与 LLM_MODEL_NAME，则导入为模型配置。

    - 已存在相同 provider+model_name 的配置时跳过（用户可在界面修改）
    - 数据库中没有任何模型时，导入的配置自动设为默认模型
    - API Key 加密入库，不写入日志
    """
    settings = get_settings()
    provider = (settings.llm_provider or "").strip()
    model_name = (settings.llm_model_name or "").strip()
    api_key = (settings.llm_api_key or "").strip()

    if not model_name:
        return
    if PROVIDER_DEFAULTS.get(provider, {}).get("needs_key", True) and not api_key:
        logger.info("LLM_MODEL_NAME 已配置但 LLM_API_KEY 为空，跳过自动导入")
        return

    db = SessionLocal()
    try:
        existing = (
            db.query(LLMModelConfig)
            .filter(LLMModelConfig.provider == provider, LLMModelConfig.model_name == model_name)
            .first()
        )
        if existing:
            # 补齐 API Key（允许用户在 .env 更新后同步）
            if api_key:
                existing.api_key_encrypted = encrypt_api_key(api_key)
                if settings.llm_base_url:
                    existing.base_url = settings.llm_base_url
                db.commit()
                logger.info("已更新 .env 中模型的 API Key: %s", existing.name)
            return

        has_any = db.query(LLMModelConfig).count() > 0
        label = provider or "custom"
        config = LLMModelConfig(
            id=f"model_{uuid.uuid4().hex[:16]}",
            provider=provider or "custom",
            name=f"{label} · {model_name}",
            model_name=model_name,
            api_key_encrypted=encrypt_api_key(api_key),
            base_url=settings.llm_base_url,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout,
            is_default=not has_any,
        )
        db.add(config)
        db.commit()
        logger.info("已从 .env 导入模型配置: %s（默认=%s）", config.name, config.is_default)
    finally:
        db.close()
