#!/usr/bin/env python3
"""
下载本地模型
- Embedding: Chinese-CLIP ViT-H-14 (1024 维)
- ASR: faster-whisper small
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def download_embedding():
    """下载 Chinese-CLIP ViT-H-14"""
    from backend.core.config import Config

    print("=" * 50)
    print("下载 Embedding 模型: Chinese-CLIP ViT-H-14")
    print("=" * 50)
    try:
        import torch
        from cn_clip.clip import load_from_name
        from PIL import Image

        download_root = os.path.join(Config.MODELS_CACHE_DIR, "chinese-clip")
        os.makedirs(download_root, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model, preprocess = load_from_name(
            Config.CHINESE_CLIP_MODEL, device=device, download_root=download_root
        )
        dummy = preprocess(Image.new("RGB", (224, 224), color=0)).unsqueeze(0).to(device)
        with torch.no_grad():
            feat = model.encode_image(dummy)
            feat = feat / feat.norm(dim=-1, keepdim=True)
        print(f"Chinese-CLIP 已就绪，向量维度: {feat.shape[-1]}")
        return True
    except ImportError as e:
        print(f"请先安装: pip install cn-clip torch pillow")
        print(f"错误: {e}")
        return False
    except Exception as e:
        print(f"下载失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def download_asr():
    """下载 faster-whisper small"""
    from backend.core.config import Config

    print("=" * 50)
    print("下载 ASR 模型: faster-whisper small")
    print("=" * 50)
    try:
        import torch
        from faster_whisper import WhisperModel

        download_root = os.path.join(Config.MODELS_CACHE_DIR, "whisper")
        os.makedirs(download_root, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        model = WhisperModel(
            Config.WHISPER_MODEL_SIZE,
            device=device,
            compute_type=compute_type,
            download_root=download_root,
        )
        print("faster-whisper small 已就绪")
        return True
    except ImportError as e:
        print(f"请先安装: pip install faster-whisper")
        print(f"错误: {e}")
        return False
    except Exception as e:
        print(f"下载失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    from backend.core.config import Config

    print(f"模型保存到: {Config.MODELS_CACHE_DIR}\n")
    ok_emb = download_embedding()
    print()
    ok_asr = download_asr()
    print()
    if ok_emb and ok_asr:
        print("所有本地模型下载完成")
    else:
        print("部分模型下载失败，请检查依赖后重试")
        sys.exit(1)


if __name__ == "__main__":
    main()
