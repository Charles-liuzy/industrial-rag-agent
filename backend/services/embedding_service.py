"""本地 BGE-M3 Embedding 服务。

- 基于 sentence-transformers 本地加载，支持 CPU / CUDA 自动检测
- 实现 LangChain Embeddings 接口，供 Chroma 等组件使用
- 进程内单例，避免每次查询重复加载模型
- BGE 系列模型查询时需要添加指令前缀（query_instruction）
"""
import logging
import threading

from langchain_core.embeddings import Embeddings

from backend.core.config import get_settings

logger = logging.getLogger(__name__)

BGE_QUERY_INSTRUCTION = (
    "为这个句子生成表示以用于检索相关文章："
)


class BGEEmbedding(Embeddings):
    """BGE-M3 本地 Embedding，实现 LangChain Embeddings 协议。"""

    def __init__(self, model_path: str | None = None, device: str | None = None):
        settings = get_settings()
        self.model_path = model_path or settings.embedding_model_path
        self._device_pref = device or settings.embedding_device
        self._model = None
        self._lock = threading.Lock()
        self.device: str = "cpu"

    def _resolve_device(self) -> str:
        if self._device_pref and self._device_pref != "auto":
            return self._device_pref
        try:
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        """显式加载模型（首次 embed 时自动调用）。"""
        with self._lock:
            if self._model is not None:
                return
            from sentence_transformers import SentenceTransformer

            self.device = self._resolve_device()
            logger.info("正在加载 Embedding 模型 %s（设备: %s）...", self.model_path, self.device)
            self._model = SentenceTransformer(self.model_path, device=self.device)
            logger.info("Embedding 模型加载完成，维度: %s", self._model.get_sentence_embedding_dimension())

    def unload(self) -> None:
        with self._lock:
            self._model = None

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self._model is None:
            self.load()
        vectors = self._model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 200,
        )
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        if self._model is None:
            self.load()
        # BGE 中文检索约定：query 加指令前缀，document 不加
        prefixed = f"{BGE_QUERY_INSTRUCTION}{text}"
        vector = self._model.encode([prefixed], normalize_embeddings=True)
        return vector[0].tolist()


# 进程内单例
_default_embedding: BGEEmbedding | None = None
_singleton_lock = threading.Lock()


def get_embedding_service() -> BGEEmbedding:
    """获取全局唯一的 Embedding 服务实例。"""
    global _default_embedding
    with _singleton_lock:
        if _default_embedding is None:
            _default_embedding = BGEEmbedding()
        return _default_embedding


def reload_embedding_service(model_path: str | None = None, device: str | None = None) -> BGEEmbedding:
    """更换模型路径/设备后重建单例。"""
    global _default_embedding
    with _singleton_lock:
        if _default_embedding is not None:
            _default_embedding.unload()
        _default_embedding = BGEEmbedding(model_path=model_path, device=device)
        return _default_embedding
