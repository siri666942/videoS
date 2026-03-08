"""
文本嵌入模型封装
使用阿里云百炼 text-embedding-v4 模型
"""
import os
from typing import List, Union
from openai import OpenAI
from config import Config


class EmbeddingModel:
    """
    文本嵌入模型类
    使用OpenAI兼容接口调用阿里云百炼的text-embedding-v4模型
    
    # 注意：与Java不同，Python使用类型提示(Type Hints)来声明参数类型，
    # 但这只是提示，不会在运行时强制检查类型
    """
    
    def __init__(self):
        """初始化OpenAI客户端"""
        self.client = OpenAI(
            api_key=Config.DASHSCOPE_API_KEY,
            base_url=Config.DASHSCOPE_BASE_URL
        )
        self.model = Config.EMBEDDING_MODEL
        self.dimension = Config.EMBEDDING_DIMENSION
    
    def embed_text(self, text: str) -> List[float]:
        """
        将单个文本转换为向量
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表（浮点数列表）
        """
        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )
        return response.data[0].embedding
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量将文本转换为向量
        
        Args:
            texts: 输入文本列表
            
        Returns:
            向量列表的列表
            
        # 注意：Python的列表(list)类似于Java的ArrayList，
        # 但Python列表可以存储任意类型的元素
        """
        if not texts:
            return []
        
        # 阿里云API支持批量处理，一次最多处理10条
        batch_size = 10
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = self.client.embeddings.create(
                model=self.model,
                input=batch
            )
            # 按照输入顺序提取embedding
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)
        
        return all_embeddings


# 测试代码
if __name__ == "__main__":
    model = EmbeddingModel()
    
    # 测试单个文本
    text = "这是一个测试文本"
    embedding = model.embed_text(text)
    print(f"文本: {text}")
    print(f"向量维度: {len(embedding)}")
    print(f"向量前5个值: {embedding[:5]}")
    
    # 测试批量文本
    texts = ["第一个文本", "第二个文本", "第三个文本"]
    embeddings = model.embed_texts(texts)
    print(f"\n批量处理 {len(texts)} 个文本")
    print(f"返回 {len(embeddings)} 个向量")
