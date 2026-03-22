"""
存储模块
向量存储：FAISS（默认）或 Qdrant
"""
from .faiss_store import FAISSStore, SearchResult
from .qdrant_store import QdrantStore
from backend.core.config import use_qdrant


def get_vector_store(user_id: str):
    """根据配置返回向量存储实例"""
    if use_qdrant():
        store = QdrantStore(user_id=user_id)
    else:
        store = FAISSStore(user_id=user_id)
    if hasattr(store, "load"):
        store.load()
    return store


__all__ = ["FAISSStore", "QdrantStore", "SearchResult", "get_vector_store"]
