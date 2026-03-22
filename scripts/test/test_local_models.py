#!/usr/bin/env python3
"""
本地模型测试脚本
测试 Embedding（文本/图片）与 ASR 的本地优先 + API 回退
运行: python scripts/test/test_local_models.py
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)


def create_test_audio(path: str, duration_sec: float = 1.0):
    """生成短测试 WAV（静音）"""
    import wave
    import struct

    sample_rate = 16000
    n_frames = int(sample_rate * duration_sec)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        for _ in range(n_frames):
            w.writeframes(struct.pack("h", 0))


def create_test_image(path: str):
    """生成简单测试图片"""
    from PIL import Image

    img = Image.new("RGB", (224, 224), color=(100, 150, 200))
    img.save(path)


def test_embedding_text():
    """测试 Embedding 文本"""
    from backend.models.embedding import EmbeddingModel

    print("\n【1. Embedding 文本】")
    model = EmbeddingModel()
    emb = model.embed_text("测试")
    ok = len(emb) == 1024 and all(isinstance(x, (int, float)) for x in emb[:5])
    status = "通过" if ok else "失败"
    print(f"  向量维度: {len(emb)}, 结果: {status}")
    return ok


def _safe_remove(path: str):
    """Windows 上文件可能被占用，忽略删除失败"""
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def test_embedding_image():
    """测试 Embedding 图片"""
    from backend.models.embedding import EmbeddingModel

    print("\n【2. Embedding 图片】")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        img_path = f.name
    try:
        create_test_image(img_path)
        model = EmbeddingModel()
        emb = model.embed_image(img_path)
        ok = len(emb) == 1024 and all(isinstance(x, (int, float)) for x in emb[:5])
        status = "通过" if ok else "失败"
        print(f"  向量维度: {len(emb)}, 结果: {status}")
        return ok
    finally:
        _safe_remove(img_path)


def test_embedding_images():
    """测试 Embedding 批量图片（embed_images）"""
    from backend.models.embedding import EmbeddingModel

    print("\n【3. Embedding 批量图片】")
    paths = []
    try:
        for i in range(3):
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                p = f.name
            paths.append(p)
            create_test_image(p)
        model = EmbeddingModel()
        embs = model.embed_images(paths)
        ok = (
            len(embs) == 3
            and all(len(e) == 1024 for e in embs)
            and all(all(isinstance(x, (int, float)) for x in emb[:5]) for emb in embs)
        )
        status = "通过" if ok else "失败"
        print(f"  批量 {len(paths)} 张, 向量维度: {len(embs[0]) if embs else 0}, 结果: {status}")
        return ok
    finally:
        for p in paths:
            _safe_remove(p)


def test_asr():
    """测试 ASR"""
    from backend.models.asr import ASRModel

    print("\n【4. ASR 语音识别】")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        audio_path = f.name
    try:
        create_test_audio(audio_path)
        model = ASRModel()
        result = model.transcribe_file(audio_path)
        ok = (
            isinstance(result.full_text, str)
            and isinstance(result.segments, list)
            and isinstance(result.duration, (int, float))
        )
        status = "通过" if ok else "失败"
        print(f"  full_text={result.full_text!r}, segments={len(result.segments)}, 结果: {status}")
        return ok
    finally:
        _safe_remove(audio_path)


def main():
    print("=" * 50)
    print("本地模型 测试")
    print("=" * 50)

    results = []
    results.append(("Embedding 文本", test_embedding_text()))
    results.append(("Embedding 图片", test_embedding_image()))
    results.append(("Embedding 批量图片", test_embedding_images()))
    results.append(("ASR", test_asr()))

    print("\n" + "=" * 50)
    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print(f"通过: {passed}/{total}")
    print("=" * 50)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
