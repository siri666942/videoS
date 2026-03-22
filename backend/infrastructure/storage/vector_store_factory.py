from __future__ import annotations

from backend.core.settings import Settings


class VectorStoreFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def get_store(self, user_id: str):
        if self.settings.use_qdrant:
            from backend.storage.qdrant_store import QdrantStore

            store = QdrantStore(user_id=user_id)
        else:
            from backend.storage.faiss_store import FAISSStore

            store = FAISSStore(user_id=user_id)
        if hasattr(store, "load"):
            store.load()
        return store
