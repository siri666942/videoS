"""
嵌入模型封装
始终优先本地 Chinese-CLIP，失败则回退阿里云 multimodal-embedding-v1 API
文本与图片在同一语义空间，支持跨模态检索（以文搜图、以图搜图）
"""
import os
import base64
import requests
from typing import List, Optional, Tuple
from PIL import Image

from backend.core.config import Config

# 多模态 API 端点（与 OpenAI 兼容接口不同）
MULTIMODAL_EMBEDDING_URL = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/multimodal-embedding/multimodal-embedding"


class EmbeddingModel:
    """
    嵌入模型类
    始终先走本地 Chinese-CLIP，失败则回退 API
    文本与图片向量在同一语义空间，支持跨模态检索
    """

    def __init__(self):
        self.multimodal_model = Config.MULTIMODAL_EMBEDDING_MODEL
        self.dimension = Config.EMBEDDING_DIMENSION
        self._local_model: Optional[object] = None
        self._preprocess = None
        self._device: Optional[str] = None
        self._clip_module = None

    def _load_local_model(self) -> Tuple[object, object]:
        """懒加载 Chinese-CLIP"""
        if self._local_model is not None:
            return self._local_model, self._preprocess
        import cn_clip.clip as clip
        from cn_clip.clip import load_from_name

        self._clip_module = clip
        download_root = os.path.join(Config.MODELS_CACHE_DIR, "chinese-clip")
        os.makedirs(download_root, exist_ok=True)
        self._device = "cuda" if __import__("torch").cuda.is_available() else "cpu"
        self._local_model, self._preprocess = load_from_name(
            Config.CHINESE_CLIP_MODEL,
            device=self._device,
            download_root=download_root,
        )
        self._local_model.eval()
        return self._local_model, self._preprocess

    def _embed_text_local(self, text: str) -> List[float]:
        """本地 Chinese-CLIP 文本编码"""
        model, preprocess = self._load_local_model()
        clip = self._clip_module
        import torch

        tokens = clip.tokenize([text]).to(self._device)
        with torch.no_grad():
            feats = model.encode_text(tokens)
            feats = feats / feats.norm(dim=-1, keepdim=True)
        return feats[0].cpu().tolist()

    def _embed_texts_local(self, texts: List[str]) -> List[List[float]]:
        """本地批量文本编码"""
        if not texts:
            return []
        model, preprocess = self._load_local_model()
        clip = self._clip_module
        import torch

        batch_size = 32
        all_feats = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            tokens = clip.tokenize(batch).to(self._device)
            with torch.no_grad():
                feats = model.encode_text(tokens)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            all_feats.extend(feats.cpu().tolist())
        return all_feats

    def _embed_image_local(self, image_path: str) -> List[float]:
        """本地 Chinese-CLIP 图片编码"""
        model, preprocess = self._load_local_model()
        import torch

        img = Image.open(image_path).convert("RGB")
        inp = preprocess(img).unsqueeze(0).to(self._device)
        with torch.no_grad():
            feats = model.encode_image(inp)
            feats = feats / feats.norm(dim=-1, keepdim=True)
        return feats[0].cpu().tolist()

    def _embed_images_local(self, image_paths: List[str]) -> List[List[float]]:
        """本地批量图片编码"""
        if not image_paths:
            return []
        model, preprocess = self._load_local_model()
        import torch

        batch_size = 16
        all_feats = []
        for i in range(0, len(image_paths), batch_size):
            paths_batch = image_paths[i : i + batch_size]
            imgs = []
            for p in paths_batch:
                img = Image.open(p).convert("RGB")
                imgs.append(preprocess(img))
            inp = torch.stack(imgs).to(self._device)
            with torch.no_grad():
                feats = model.encode_image(inp)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            all_feats.extend(feats.cpu().tolist())
        return all_feats

    def embed_text(self, text: str) -> List[float]:
        """将单个文本转换为向量，先本地再 API"""
        try:
            return self._embed_text_local(text)
        except Exception as e:
            print(f"[Embedding] 本地失败，回退 API: {e}")
            return self._call_multimodal_api([{"text": text}])[0]

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """批量将文本转换为向量，先本地再 API"""
        if not texts:
            return []
        try:
            return self._embed_texts_local(texts)
        except Exception as e:
            print(f"[Embedding] 本地批量失败，回退 API: {e}")
            batch_size = 20
            all_embeddings = []
            for i in range(0, len(texts), batch_size):
                batch = [{"text": t} for t in texts[i : i + batch_size]]
                embs = self._call_multimodal_api(batch)
                all_embeddings.extend(embs)
            return all_embeddings

    def _call_multimodal_api(self, contents: List[dict]) -> List[List[float]]:
        """
        调用多模态 Embedding API
        contents: [{"text": "..."}] 或 [{"image": "data:image/xxx;base64,..."}]
        """
        if not contents:
            return []
        if not Config.DASHSCOPE_API_KEY:
            raise RuntimeError(
                "API 回退需要配置 DASHSCOPE_API_KEY，请在 .env 中设置或导出环境变量"
            )

        headers = {
            "Authorization": f"Bearer {Config.DASHSCOPE_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.multimodal_model,
            "input": {"contents": contents},
        }

        resp = requests.post(
            MULTIMODAL_EMBEDDING_URL, headers=headers, json=payload, timeout=60
        )
        resp.raise_for_status()
        data = resp.json()

        if "output" not in data or "embeddings" not in data["output"]:
            raise RuntimeError(f"多模态 Embedding 返回异常: {data}")

        embeddings = sorted(data["output"]["embeddings"], key=lambda x: x["index"])
        return [e["embedding"] for e in embeddings]

    def _image_to_base64_uri(self, image_path: str) -> str:
        """将本地图片转为 Data URI"""
        ext = os.path.splitext(image_path)[1].lower()
        fmt_map = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp", ".bmp": "bmp"}
        fmt = fmt_map.get(ext, "jpeg")
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/{fmt};base64,{b64}"

    def embed_image(self, image_path: str) -> List[float]:
        """将单张图片转换为向量，先本地再 API"""
        try:
            return self._embed_image_local(image_path)
        except Exception as e:
            print(f"[Embedding] 本地图片失败，回退 API: {e}")
            uri = self._image_to_base64_uri(image_path)
            return self._call_multimodal_api([{"image": uri}])[0]

    def embed_images(self, image_paths: List[str]) -> List[List[float]]:
        """批量将图片转换为向量，先本地批量再 API 逐张 fallback"""
        if not image_paths:
            return []
        try:
            return self._embed_images_local(image_paths)
        except Exception as e:
            print(f"[Embedding] 本地批量图片失败，回退逐张 API: {e}")
            return [self.embed_image(p) for p in image_paths]


# 测试代码
if __name__ == "__main__":
    model = EmbeddingModel()
    text = "这是一个测试文本"
    embedding = model.embed_text(text)
    print(f"文本: {text}")
    print(f"向量维度: {len(embedding)}")
