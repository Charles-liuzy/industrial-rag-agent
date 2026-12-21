"""全局配置，基于 pydantic-settings，支持 .env 与环境变量覆盖。"""
import os
from functools import lru_cache
from pathlib import Path

# 在任何第三方库（huggingface_hub 等）读取环境变量之前，先手动加载 .env
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_env_file = _PROJECT_ROOT / ".env"
if _env_file.exists():
    try:
        for _line in _env_file.read_text(encoding="utf-8").splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _, _v = _line.partition("=")
                os.environ.setdefault(_k.strip(), _v.strip())
    except OSError:
        pass

from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录（backend/core/config.py -> 上三级）
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 8000

    data_dir: Path = PROJECT_ROOT / "data"
    upload_dir: Path = PROJECT_ROOT / "data" / "uploads"
    chroma_dir: Path = PROJECT_ROOT / "data" / "chroma"
    models_dir: Path = PROJECT_ROOT / "data" / "models"
    database_dir: Path = PROJECT_ROOT / "data" / "database"
    secret_key_file: Path = PROJECT_ROOT / "data" / "secret.key"

    # Embedding 模型：HF 名称或本地路径
    embedding_model_path: str = "BAAI/bge-m3"
    embedding_device: str = "auto"  # auto / cpu / cuda

    # API Key 加密密钥（空则自动生成）
    secret_key: str = ""

    max_upload_mb: int = 50

    # ---- 通过 .env 预配置大语言模型（启动时自动导入为模型配置，可在界面继续修改）----
    llm_provider: str = ""      # openai / deepseek / qwen / zhipu / ollama / openai_compatible / custom
    llm_model_name: str = ""
    llm_api_key: str = ""       # 推荐保持为空、在界面配置；此处填写则启动时自动导入
    llm_base_url: str = ""
    llm_temperature: float = 0.3
    llm_max_tokens: int = 4096
    llm_timeout: float = 60.0

    # 默认文本切片参数（可在系统设置中修改）
    default_chunk_size: int = 800
    default_chunk_overlap: int = 120

    # 默认检索参数
    default_top_k: int = 5
    default_similarity_threshold: float = 0.3

    # Agent 运行限制
    agent_max_iterations: int = 8
    agent_timeout_seconds: int = 120
    llm_request_timeout: float = 60.0
    llm_max_retries: int = 2

    def ensure_dirs(self) -> None:
        # 相对路径统一解析到项目根目录，避免依赖启动时的工作目录
        for attr in ("data_dir", "upload_dir", "chroma_dir", "models_dir", "database_dir"):
            p = getattr(self, attr)
            if isinstance(p, Path) and not p.is_absolute():
                p = (PROJECT_ROOT / p).resolve()
                setattr(self, attr, p)
        for d in (
            self.data_dir,
            self.upload_dir,
            self.chroma_dir,
            self.models_dir,
            self.database_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
