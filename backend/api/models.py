"""模型管理 API。API Key 只进不出：创建/更新时接收，任何响应均不含明文。"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.security import decrypt_api_key, encrypt_api_key, mask_api_key
from backend.database.db import get_db
from backend.database.models import LLMModelConfig
from backend.schemas.common import (
    LLMModelCreate,
    LLMModelOut,
    LLMModelUpdate,
    ModelTestResult,
)
from backend.services.llm_factory import test_connection

router = APIRouter(prefix="/api/models", tags=["models"])


def _to_out(config: LLMModelConfig) -> LLMModelOut:
    plain = decrypt_api_key(config.api_key_encrypted)
    out = LLMModelOut.model_validate(config)
    out.api_key_masked = mask_api_key(plain)
    return out


def _clear_default(db: Session) -> None:
    db.query(LLMModelConfig).update({LLMModelConfig.is_default: False})
    db.flush()


@router.get("", response_model=list[LLMModelOut])
def list_models(db: Session = Depends(get_db)):
    return [_to_out(c) for c in db.query(LLMModelConfig).all()]


@router.post("", response_model=LLMModelOut)
def create_model(payload: LLMModelCreate, db: Session = Depends(get_db)):
    if payload.is_default:
        _clear_default(db)
    config = LLMModelConfig(
        id=f"model_{uuid.uuid4().hex[:16]}",
        provider=payload.provider,
        name=payload.name,
        model_name=payload.model_name,
        api_key_encrypted=encrypt_api_key(payload.api_key),
        base_url=payload.base_url,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
        timeout=payload.timeout,
        is_default=payload.is_default or db.query(LLMModelConfig).count() == 0,
    )
    db.add(config)
    db.commit()
    return _to_out(config)


@router.put("/{model_id}", response_model=LLMModelOut)
def update_model(model_id: str, payload: LLMModelUpdate, db: Session = Depends(get_db)):
    config = db.get(LLMModelConfig, model_id)
    if config is None:
        raise HTTPException(404, "模型配置不存在")
    data = payload.model_dump(exclude_unset=True)
    if "api_key" in data:
        if data["api_key"]:  # 空串表示不修改
            config.api_key_encrypted = encrypt_api_key(data.pop("api_key"))
        else:
            data.pop("api_key")
    if data.get("is_default"):
        _clear_default(db)
    for key, value in data.items():
        setattr(config, key, value)
    db.commit()
    return _to_out(config)


@router.delete("/{model_id}")
def delete_model(model_id: str, db: Session = Depends(get_db)):
    config = db.get(LLMModelConfig, model_id)
    if config is None:
        raise HTTPException(404, "模型配置不存在")
    db.delete(config)
    db.commit()
    return {"ok": True}


@router.post("/{model_id}/test", response_model=ModelTestResult)
def test_model(model_id: str, db: Session = Depends(get_db)):
    config = db.get(LLMModelConfig, model_id)
    if config is None:
        raise HTTPException(404, "模型配置不存在")
    return ModelTestResult(**test_connection(config))
