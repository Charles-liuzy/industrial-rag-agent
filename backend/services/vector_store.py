"""ChromaDB 向量存储服务。

- 本地持久化：data/chroma/
- 每个知识库一个独立 Collection（隔离数据）
- 支持增量添加、按 document_id 删除、重建、相似度/MMR 检索、Metadata Filter
"""
import logging
import re
import threading

from langchain_chroma import Chroma

from backend.core.config import get_settings
from backend.services.embedding_service import get_embedding_service

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_store_cache: dict[str, Chroma] = {}


def _collection_name(kb_id: str) -> str:
    # Chroma collection 命名约束：字母数字下划线连字符，长度 3-63
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", kb_id)
    return f"kb_{safe}"


def get_store(kb_id: str) -> Chroma:
    """获取（或创建）指定知识库对应的 Chroma 向量存储。"""
    with _lock:
        store = _store_cache.get(kb_id)
        if store is None:
            settings = get_settings()
            store = Chroma(
                collection_name=_collection_name(kb_id),
                embedding_function=get_embedding_service(),
                persist_directory=str(settings.chroma_dir),
            )
            _store_cache[kb_id] = store
        return store


def drop_store(kb_id: str) -> None:
    """删除整个知识库的 Collection。"""
    with _lock:
        _store_cache.pop(kb_id, None)
    settings = get_settings()
    store = Chroma(
        collection_name=_collection_name(kb_id),
        embedding_function=get_embedding_service(),
        persist_directory=str(settings.chroma_dir),
    )
    try:
        store.delete_collection()
        logger.info("已删除知识库向量集合 %s", kb_id)
    except Exception as exc:
        logger.warning("删除向量集合 %s 时出现: %s", kb_id, exc)


def add_documents(kb_id: str, documents: list) -> int:
    """向知识库增量写入文档块。"""
    if not documents:
        return 0
    store = get_store(kb_id)
    store.add_documents(documents)
    return len(documents)


def delete_document_vectors(kb_id: str, document_id: str) -> int:
    """删除指定文档的所有向量（按 metadata document_id 过滤）。"""
    store = get_store(kb_id)
    try:
        # 先查数量再删，返回删除条数
        existing = store.get(where={"document_id": document_id})
        count = len(existing["ids"]) if existing and existing.get("ids") else 0
        if count:
            store.delete(where={"document_id": document_id})
        return count
    except Exception as exc:
        logger.error("删除文档向量失败 %s/%s: %s", kb_id, document_id, exc)
        raise


def count_documents(kb_id: str) -> int:
    store = get_store(kb_id)
    try:
        return store._collection.count()
    except Exception:
        return 0


def similarity_search(
    kb_id: str,
    query: str,
    top_k: int = 5,
    score_threshold: float = 0.0,
    filter: dict | None = None,
) -> list[tuple[object, float]]:
    """相似度检索，返回 (Document, distance) 列表，distance=1-score。"""
    store = get_store(kb_id)
    kwargs: dict = {"k": top_k}
    if filter:
        kwargs["filter"] = filter
    results = store.similarity_search_with_score(query, **kwargs)
    return [(doc, score) for doc, score in results if (1 - score) >= score_threshold]


def mmr_search(
    kb_id: str,
    query: str,
    top_k: int = 5,
    fetch_k: int = 20,
    filter: dict | None = None,
) -> list[object]:
    """MMR 多样性检索。"""
    store = get_store(kb_id)
    kwargs: dict = {"k": top_k, "fetch_k": fetch_k}
    if filter:
        kwargs["filter"] = filter
    return store.max_marginal_relevance_search(query, **kwargs)
