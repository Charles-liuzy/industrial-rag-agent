"""Pydantic 请求/响应模型。"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------- 模型管理 ----------

class LLMModelBase(BaseModel):
    provider: str = Field(default="openai_compatible", description="openai/openai_compatible/deepseek/qwen/zhipu/ollama/custom")
    name: str = Field(..., min_length=1, max_length=128)
    model_name: str = Field(..., min_length=1, max_length=128)
    base_url: str = ""
    temperature: float = 0.3
    max_tokens: int = 4096
    timeout: float = 60.0
    is_default: bool = False


class LLMModelCreate(LLMModelBase):
    api_key: str = ""  # 仅在创建/更新时传入，永不明文返回


class LLMModelUpdate(BaseModel):
    provider: str | None = None
    name: str | None = None
    model_name: str | None = None
    api_key: str | None = None  # None 表示不修改
    base_url: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    timeout: float | None = None
    is_default: bool | None = None


class LLMModelOut(BaseModel):
    id: str
    provider: str
    name: str
    model_name: str
    base_url: str
    temperature: float
    max_tokens: int
    timeout: float
    is_default: bool
    api_key_masked: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


class ModelTestResult(BaseModel):
    ok: bool
    latency_ms: int = 0
    message: str = ""


# ---------- 知识库 ----------

class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    chunk_size: int = 800
    chunk_overlap: int = 120


class KnowledgeBaseOut(BaseModel):
    id: str
    name: str
    description: str
    chunk_size: int
    chunk_overlap: int
    document_count: int = 0
    chunk_count: int = 0
    created_at: datetime


# ---------- 文档 ----------

class DocumentOut(BaseModel):
    id: str
    knowledge_base_id: str
    filename: str
    file_size: int
    page_count: int
    chunk_count: int
    status: str
    error_message: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------- RAG ----------

class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    knowledge_base_id: str
    top_k: int = 5
    similarity_threshold: float = 0.0
    search_type: Literal["similarity", "mmr"] = "similarity"
    filter: dict[str, Any] | None = None


class SourceReference(BaseModel):
    source: str
    page: int
    chunk_id: str
    score: float = 0.0
    content: str = ""


class RAGSearchResult(BaseModel):
    query: str
    results: list[SourceReference]


# ---------- Agent 对话 ----------

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: str | None = None
    model_config_id: str | None = None
    knowledge_base_id: str | None = None


# ---------- 系统设置 ----------

class SettingsUpdate(BaseModel):
    chunk_size: int | None = None
    chunk_overlap: int | None = None
    top_k: int | None = None
    similarity_threshold: float | None = None
    embedding_model_path: str | None = None
