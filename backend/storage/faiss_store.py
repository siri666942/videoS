"""
FAISS向量存储模块
负责向量的存储、索引和检索
"""
import os
import json
import pickle
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np
import faiss

from backend.core.config import Config
from backend.processing.chunker import ContentChunk


@dataclass
class SearchResult:
    """
    搜索结果数据类
    """
    chunk: ContentChunk      # 匹配的内容片段
    score: float             # 相似度分数（越高越相似）
    rank: int                # 排名（从1开始）


class FAISSStore:
    """
    FAISS向量存储类
    使用FAISS库实现高效的向量相似度搜索
    支持按用户隔离索引
    """
    
    def __init__(
        self,
        user_id: str = None,
        index_dir: str = None,
        dimension: int = None
    ):
        """
        初始化FAISS存储
        
        Args:
            user_id: 用户ID，用于按用户隔离索引
            index_dir: 索引存储目录（若提供则忽略 user_id 的路径）
            dimension: 向量维度
        """
        if index_dir:
            self.index_dir = index_dir
        elif user_id:
            dirs = Config.get_user_dirs(user_id)
            self.index_dir = dirs["index"]
            Config.ensure_user_dirs(user_id)
        else:
            self.index_dir = Config.INDEX_DIR
        
        self.dimension = dimension or Config.EMBEDDING_DIMENSION
        os.makedirs(self.index_dir, exist_ok=True)
        
        self.index: Optional[faiss.Index] = None
        self.metadata: List[Dict[str, Any]] = []
        self.index_file = os.path.join(self.index_dir, "faiss.index")
        self.metadata_file = os.path.join(self.index_dir, "metadata.json")
    
    def create_index(self):
        """
        创建新的FAISS索引
        使用IndexFlatIP（内积）进行精确搜索
        
        # 注意：对于归一化的向量，内积等价于余弦相似度
        """
        # 使用IndexFlatIP进行内积搜索
        # 对于归一化向量，内积 = 余弦相似度
        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata = []
        print(f"创建新索引，维度: {self.dimension}")
    
    def add_chunks(
        self,
        chunks: List[ContentChunk],
        embeddings: List[List[float]],
        chunk_ids: List[str] = None,
    ):
        """
        添加内容片段和对应的向量到索引
        
        Args:
            chunks: 内容片段列表
            embeddings: 对应的向量列表
        """
        if self.index is None:
            self.create_index()
        
        if len(chunks) != len(embeddings):
            raise ValueError("chunks和embeddings的数量必须相同")
        
        if not chunks:
            return
        
        # 转换为numpy数组并归一化
        vectors = np.array(embeddings, dtype=np.float32)
        
        # 归一化向量（使内积等于余弦相似度）
        faiss.normalize_L2(vectors)
        
        # 添加到索引
        self.index.add(vectors)
        
        # 保存元数据
        for chunk in chunks:
            self.metadata.append(chunk.to_dict())
        
        print(f"添加了 {len(chunks)} 个片段到索引，当前总数: {self.index.ntotal}")
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = None
    ) -> List[SearchResult]:
        """
        搜索最相似的内容片段
        
        Args:
            query_embedding: 查询向量
            top_k: 返回结果数量
            
        Returns:
            SearchResult列表，按相似度降序排列
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        top_k = top_k or Config.TOP_K_RESULTS
        top_k = min(top_k, self.index.ntotal)
        
        # 转换查询向量并归一化
        query_vector = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_vector)
        
        # 搜索
        scores, indices = self.index.search(query_vector, top_k)
        
        # 构建结果
        results = []
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0]), start=1):
            if idx < 0:  # FAISS返回-1表示没有足够的结果
                continue
            
            chunk_data = self.metadata[idx]
            chunk = ContentChunk.from_dict(chunk_data)
            
            results.append(SearchResult(
                chunk=chunk,
                score=float(score),  # 内积分数，范围[-1, 1]，1表示完全相似
                rank=rank
            ))
        
        return results
    
    def save(self):
        """
        保存索引和元数据到文件
        """
        if self.index is None:
            print("没有索引可保存")
            return
        
        # 保存FAISS索引
        faiss.write_index(self.index, self.index_file)
        print(f"索引已保存到: {self.index_file}")
        
        # 保存元数据
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        print(f"元数据已保存到: {self.metadata_file}")
    
    def load(self) -> bool:
        """
        从文件加载索引和元数据
        
        Returns:
            是否成功加载
        """
        if not os.path.exists(self.index_file) or not os.path.exists(self.metadata_file):
            print("索引文件不存在")
            return False
        
        try:
            # 加载FAISS索引
            self.index = faiss.read_index(self.index_file)
            print(f"索引已加载，包含 {self.index.ntotal} 个向量")
            
            # 加载元数据
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            print(f"元数据已加载，包含 {len(self.metadata)} 条记录")
            
            return True
        except Exception as e:
            print(f"加载索引失败: {e}")
            return False
    
    def clear(self):
        """
        清空索引和元数据
        """
        self.index = None
        self.metadata = []
        
        # 删除文件
        if os.path.exists(self.index_file):
            os.remove(self.index_file)
        if os.path.exists(self.metadata_file):
            os.remove(self.metadata_file)
        
        print("索引已清空")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取索引统计信息
        
        Returns:
            统计信息字典
        """
        if self.index is None:
            return {
                "status": "未初始化",
                "total_vectors": 0,
                "dimension": self.dimension
            }
        
        # 统计不同类型的片段数量
        type_counts = {}
        video_counts = {}
        
        for item in self.metadata:
            content_type = item.get("content_type", "unknown")
            video_name = item.get("video_name", "unknown")
            
            type_counts[content_type] = type_counts.get(content_type, 0) + 1
            video_counts[video_name] = video_counts.get(video_name, 0) + 1
        
        return {
            "status": "已初始化",
            "total_vectors": self.index.ntotal,
            "dimension": self.dimension,
            "content_type_distribution": type_counts,
            "video_distribution": video_counts
        }
    
    def get_all_videos(self) -> List[str]:
        """
        获取所有已索引的视频名称
        
        Returns:
            视频名称列表
        """
        videos = set()
        for item in self.metadata:
            videos.add(item.get("video_name", ""))
        return sorted(list(videos))


# 测试代码
if __name__ == "__main__":
    store = FAISSStore()
    
    print("FAISS存储初始化成功")
    print(f"索引目录: {store.index_dir}")
    print(f"向量维度: {store.dimension}")
    
    # 尝试加载现有索引
    if store.load():
        stats = store.get_stats()
        print(f"\n索引统计: {stats}")
    else:
        print("\n没有现有索引，需要创建新索引")
    
    print("\n使用示例:")
    print("# 创建索引并添加数据")
    print("store.create_index()")
    print("store.add_chunks(chunks, embeddings)")
    print("store.save()")
    print("\n# 搜索")
    print("results = store.search(query_embedding, top_k=10)")
    print("for r in results:")
    print("    print(f'{r.rank}. [{r.score:.3f}] {r.chunk.text}')")
