#!/usr/bin/env python3
"""
初始化 .env 配置
交互式生成 .env 文件，支持纯本地模式（可不配阿里云）
"""
import os
import secrets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ROOT)
ENV_PATH = os.path.join(ROOT, ".env")


def main():
    lines = []
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH) as f:
            existing = {l.split("=", 1)[0].strip(): l for l in f if "=" in l and not l.strip().startswith("#")}
    else:
        existing = {}

    print("=" * 50)
    print("videoS 配置向导")
    print("=" * 50)

    # AUTH_JWT_SECRET
    if "AUTH_JWT_SECRET" in existing or "JWT_SECRET" in existing:
        print("\n[AUTH_JWT_SECRET/JWT_SECRET] 已存在，跳过")
    else:
        secret = secrets.token_urlsafe(32)
        lines.append(f"AUTH_JWT_SECRET={secret}")
        print(f"\n[AUTH_JWT_SECRET] 已生成随机密钥")

    # MODEL_DASHSCOPE_API_KEY（可选）
    if "MODEL_DASHSCOPE_API_KEY" in existing or "DASHSCOPE_API_KEY" in existing:
        print("[MODEL_DASHSCOPE_API_KEY/DASHSCOPE_API_KEY] 已存在，跳过")
    else:
        print("\n[MODEL_DASHSCOPE_API_KEY] 阿里云百炼 API Key（本地模型失败时回退用）")
        print("  留空 = 纯本地模式，需确保本地模型已安装")
        val = input("  输入（可留空）: ").strip()
        if val:
            lines.append(f"MODEL_DASHSCOPE_API_KEY={val}")
            print("  已保存")
        else:
            lines.append("# MODEL_DASHSCOPE_API_KEY=   # 纯本地模式可不配")
            print("  使用纯本地模式")

    # PostgreSQL（可选，不配则用 SQLite + 内存任务）
    if "DB_DATABASE_URL" in existing or "DATABASE_URL" in existing or "POSTGRES_URL" in existing:
        print("\n[DB_DATABASE_URL/DATABASE_URL/POSTGRES_URL] 已存在，跳过")
    else:
        print("\n[DB_DATABASE_URL] PostgreSQL 元数据（文件名、标签、任务状态）")
        print("  留空 = 使用默认 SQLite + FAISS")
        print("  示例: postgresql://user:pass@localhost:5432/videos")
        val = input("  输入（可留空）: ").strip()
        if val:
            lines.append(f"DB_DATABASE_URL={val}")
            print("  已保存")
        else:
            lines.append("# DB_DATABASE_URL=   # 不配则用 FAISS + 内存任务")
            print("  使用默认存储")

    # Qdrant（可选，不配则用 FAISS）
    if "STORAGE_QDRANT_URL" in existing or "QDRANT_URL" in existing or "QDRANT_HOST" in existing:
        print("\n[STORAGE_QDRANT_URL/QDRANT_URL] 已存在，跳过")
    else:
        print("\n[STORAGE_QDRANT_URL] Qdrant 向量存储")
        print("  留空 = 使用 FAISS 本地向量")
        print("  示例: http://localhost:6333")
        val = input("  输入（可留空）: ").strip()
        if val:
            lines.append(f"STORAGE_QDRANT_URL={val}")
            print("  已保存")
        else:
            lines.append("# STORAGE_QDRANT_URL=   # 不配则用 FAISS")
            print("  使用 FAISS 向量")

    if not lines:
        print("\n无需更新")
        return

    with open(ENV_PATH, "a" if existing else "w", encoding="utf-8") as f:
        if not existing:
            f.write("# videoS 环境配置\n")
        for line in lines:
            f.write(line + "\n")

    print(f"\n已写入 {ENV_PATH}")


if __name__ == "__main__":
    main()
