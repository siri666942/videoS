"""
Qdrant 向量存储模块
替代 FAISS，负责向量的存储、索引和检索
与 FAISSStore 保持相同接口
"""
import os
import uuid
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from backend.core.config import Config
from backend.processing.chunker import ContentChunk


@dataclass
class SearchResult:
    """搜索结果数据类"""
    chunk: ContentChunk
    score: float
    rank: int


class QdrantStore:
    """
    Qdrant 向量存储类
    按用户隔离：每个用户一个 collection，或单 collection + user_id 过滤
    """

    def __init__(
        self,
        user_id: str = None,
        collection_prefix: str = None,
        dimension: int = None,
    ):
        if collection_prefix:
            self.collection_name = collection_prefix
        elif user_id:
            safe_id = str(user_id).replace("-", "_")[:32]
            self.collection_name = f"videos_{safe_id}"
        else:
            self.collection_name = "videos_default"

        self.user_id = user_id
        self.dimension = dimension or Config.EMBEDDING_DIMENSION
        self._client = None

    def _get_client(self):
        """懒加载 Qdrant 客户端"""
        if self._client is not None:
            return self._client
        url = os.getenv("QDRANT_URL") or os.getenv("QDRANT_HOST", "http://localhost:6333")
        try:
            from qdrant_client import QdrantClient
            self._client = QdrantClient(url=url)
            return self._client
        except Exception as e:
            print(f"Qdrant 连接失败: {e}")
            return None

    def _ensure_collection(self):
        """确保 collection 存在"""
        client = self._get_client()
        if not client:
            return False
        try:
            from qdrant_client.http.models import Distance, VectorParams
            if not client.collection_exists(self.collection_name):
                client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.dimension,
                        distance=Distance.COSINE,
                    ),
                )
                print(f"创建 Qdrant collection: {self.collection_name}")
            return True
        except Exception as e:
            print(f"Qdrant 创建 collection 失败: {e}")
            return False

    def create_index(self):
        """创建/确保 collection 存在（兼容 FAISSStore 接口）"""
        return self._ensure_collection()

    def add_chunks(
        self,
        chunks: List[ContentChunk],
        embeddings: List[List[float]],
        chunk_ids: List[str] = None,
    ):
        """
        添加内容片段和向量到 Qdrant
        chunk_ids: 若提供则使用（来自 PostgreSQL），否则生成 UUID
        """
        if not chunks or len(chunks) != len(embeddings):
            raise ValueError("chunks 和 embeddings 数量必须相同且非空")

        client = self._get_client()
        if not client or not self._ensure_collection():
            raise RuntimeError("Qdrant 不可用")

        from qdrant_client.http.models import PointStruct
        points = []
        for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
            point_id = chunk_ids[i] if chunk_ids and i < len(chunk_ids) else str(uuid.uuid4())
            payload = {
                "video_name": chunk.video_name,
                "video_path": chunk.video_path,
                "start_time": chunk.start_time,
                "end_time": chunk.end_time,
                "content_type": chunk.content_type,
                "text": chunk.text,
                "metadata": chunk.metadata,
            }
            if self.user_id:
                payload["user_id"] = self.user_id
            points.append(PointStruct(id=point_id, vector=emb, payload=payload))

        client.upsert(collection_name=self.collection_name, points=points)
        print(f"Qdrant 添加 {len(points)} 个向量到 {self.collection_name}")

    def search(
        self,
        query_embedding: List[float],
        top_k: int = None,
        filter_user_id: str = None,
    ) -> List[SearchResult]:
        """向量检索"""
        client = self._get_client()
        if not client:
            return []
        top_k = top_k or Config.TOP_K_RESULTS
        try:
            from qdrant_client.http.models import Filter, FieldCondition, MatchValue
            query_filter = None
            if filter_user_id:
                query_filter = Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=filter_user_id))]
                )
            results_raw = client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k,
                query_filter=query_filter,
            )
            results = []
            for rank, hit in enumerate(results_raw, start=1):
                payload = hit.payload or {}
                chunk = ContentChunk(
                    video_name=payload.get("video_name", ""),
                    video_path=payload.get("video_path", ""),
                    start_time=payload.get("start_time", 0),
                    end_time=payload.get("end_time", 0),
                    content_type=payload.get("content_type", ""),
                    text=payload.get("text", ""),
                    metadata=payload.get("metadata", {}),
                )
                results.append(SearchResult(chunk=chunk, score=float(hit.score), rank=rank))
            return results
        except Exception as e:
            print(f"Qdrant 检索失败: {e}")
            return []

    def save(self):
        """Qdrant 为服务端存储，无需本地 save（兼容接口，空实现）"""
        pass

    def load(self) -> bool:
        """检查 collection 是否存在（兼容接口）"""
        client = self._get_client()
        if not client:
            return False
        return client.collection_exists(self.collection_name)

    def clear(self):
        """清空当前用户的向量"""
        client = self._get_client()
        if not client:
            return
        try:
            if client.collection_exists(self.collection_name):
                client.delete_collection(self.collection_name)
                print(f"Qdrant 已删除 collection: {self.collection_name}")
        except Exception as e:
            print(f"Qdrant 清空失败: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """获取索引统计"""
        client = self._get_client()
        if not client:
            return {"status": "未连接", "total_vectors": 0, "dimension": self.dimension}
        try:
            info = client.get_collection(self.collection_name)
            count = info.points_count
            return {
                "status": "已初始化",
                "total_vectors": count,
                "dimension": self.dimension,
                "content_type_distribution": {},
                "video_distribution": {},
            }
        except Exception:
            return {"status": "未初始化", "total_vectors": 0, "dimension": self.dimension}

    def get_all_videos(self) -> List[str]:
        """获取已索引的视频名列表"""
        client = self._get_client()
        if not client:
            return []
        try:
            from qdrant_client.http.models import Filter, FieldCondition, MatchValue
            scroll = client.scroll(
                collection_name=self.collection_name,
                limit=10000,
                with_payload=True,
                with_vectors=False,
            )
            videos = set()
            for point in scroll[0]:
                videos.add(point.payload.get("video_name", ""))
            return sorted(list(videos))
        except Exception:
            return []
