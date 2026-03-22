"""
PostgreSQL 元数据层
存储：视频信息、文件名、标签、任务状态、chunk 元数据
"""
import os
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from backend.core.config import Config

# 延迟导入，未配置 PG 时不加载
_conn = None


def _get_pg_url() -> Optional[str]:
    """获取 PostgreSQL 连接 URL"""
    return os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")


def _get_conn():
    """获取 PostgreSQL 连接（懒加载）"""
    global _conn
    url = _get_pg_url()
    if not url:
        return None
    try:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        conn = psycopg2.connect(url, cursor_factory=RealDictCursor)
        return conn
    except Exception as e:
        print(f"PostgreSQL 连接失败: {e}")
        return None


def init_metadata_db() -> bool:
    """初始化元数据表"""
    conn = _get_conn()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS videos (
                    id UUID PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    duration FLOAT DEFAULT 0,
                    tags JSONB DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'pending',
                    progress INT DEFAULT 0,
                    message TEXT DEFAULT '',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id UUID PRIMARY KEY,
                    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
                    start_time FLOAT NOT NULL,
                    end_time FLOAT NOT NULL,
                    content_type TEXT NOT NULL,
                    text TEXT NOT NULL,
                    metadata JSONB DEFAULT '{}',
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_chunks_video ON chunks(video_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_videos_user ON videos(user_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status)")
            conn.commit()
        print("PostgreSQL 元数据表已初始化")
        return True
    except Exception as e:
        conn.rollback()
        print(f"PostgreSQL 初始化失败: {e}")
        return False
    finally:
        conn.close()


def create_video(
    user_id: str,
    filename: str,
    storage_path: str,
    task_id: str,
    duration: float = 0,
    tags: Optional[List[str]] = None,
) -> Optional[str]:
    """创建视频记录，task_id 作为 video_id，返回 video_id"""
    conn = _get_conn()
    if not conn:
        return None
    video_id = task_id
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO videos (id, user_id, filename, storage_path, duration, tags, status, progress, message)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', 0, '等待处理...')
                """,
                (video_id, user_id, filename, storage_path, duration, json.dumps(tags or [])),
            )
            conn.commit()
        return video_id
    except Exception as e:
        conn.rollback()
        print(f"创建视频记录失败: {e}")
        return None
    finally:
        conn.close()


def update_video_status(
    video_id: str,
    status: str,
    progress: int = None,
    message: str = None,
    duration: float = None,
) -> bool:
    """更新视频任务状态"""
    conn = _get_conn()
    if not conn:
        return False
    try:
        updates = ["status = %s", "updated_at = NOW()"]
        args = [status]
        if progress is not None:
            updates.append("progress = %s")
            args.append(progress)
        if message is not None:
            updates.append("message = %s")
            args.append(message)
        if duration is not None:
            updates.append("duration = %s")
            args.append(duration)
        args.append(video_id)
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE videos SET {', '.join(updates)} WHERE id = %s",
                args,
            )
            conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"更新视频状态失败: {e}")
        return False
    finally:
        conn.close()


def get_video_by_id(video_id: str) -> Optional[Dict]:
    """根据 ID 获取视频"""
    conn = _get_conn()
    if not conn:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM videos WHERE id = %s", (video_id,))
            row = cur.fetchone()
            if row:
                d = dict(row)
                if isinstance(d.get("tags"), str):
                    d["tags"] = json.loads(d["tags"]) if d["tags"] else []
                return d
        return None
    finally:
        conn.close()


def get_videos_by_user(user_id: str) -> List[Dict]:
    """获取用户所有视频"""
    conn = _get_conn()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM videos WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
            rows = cur.fetchall()
            result = []
            for r in rows:
                d = dict(r)
                if isinstance(d.get("tags"), str):
                    d["tags"] = json.loads(d["tags"]) if d["tags"] else []
                result.append(d)
            return result
    finally:
        conn.close()


def create_chunks(video_id: str, chunks_data: List[Dict]) -> List[str]:
    """批量创建 chunk 记录，返回 chunk_id 列表"""
    conn = _get_conn()
    if not conn:
        return []
    chunk_ids = []
    try:
        with conn.cursor() as cur:
            for c in chunks_data:
                chunk_id = str(uuid.uuid4())
                chunk_ids.append(chunk_id)
                cur.execute(
                    """
                    INSERT INTO chunks (id, video_id, start_time, end_time, content_type, text, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        chunk_id,
                        video_id,
                        c["start_time"],
                        c["end_time"],
                        c["content_type"],
                        c["text"],
                        json.dumps(c.get("metadata", {})),
                    ),
                )
            conn.commit()
        return chunk_ids
    except Exception as e:
        conn.rollback()
        print(f"创建 chunks 失败: {e}")
        return []
    finally:
        conn.close()


def get_chunks_by_ids(chunk_ids: List[str]) -> List[Dict]:
    """根据 chunk_id 列表获取完整 chunk 信息（含 video 字段）"""
    if not chunk_ids:
        return []
    conn = _get_conn()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            ph = ",".join(["%s"] * len(chunk_ids))
            cur.execute(
                f"""
                SELECT c.id::text, c.video_id::text, c.start_time, c.end_time, c.content_type, c.text, c.metadata,
                       v.filename as video_filename, v.storage_path as video_path
                FROM chunks c
                JOIN videos v ON c.video_id = v.id
                WHERE c.id::text IN ({ph})
                """,
                chunk_ids,
            )
            rows = cur.fetchall()
            result = []
            for r in rows:
                d = dict(r)
                if isinstance(d.get("metadata"), str):
                    d["metadata"] = json.loads(d["metadata"]) if d["metadata"] else {}
                result.append(d)
            return result
    finally:
        conn.close()


def get_chunk_ids_by_user(user_id: str) -> List[str]:
    """获取用户所有 chunk 的 id"""
    conn = _get_conn()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT c.id::text FROM chunks c JOIN videos v ON c.video_id = v.id WHERE v.user_id = %s",
                (user_id,),
            )
            return [r["id"] for r in cur.fetchall()]
    finally:
        conn.close()


def delete_video_chunks(user_id: str, video_id: str = None) -> int:
    """删除用户下某视频（或全部）的 video 记录（chunks 由 ON DELETE CASCADE 自动删除）"""
    conn = _get_conn()
    if not conn:
        return 0
    try:
        with conn.cursor() as cur:
            if video_id:
                cur.execute("DELETE FROM videos WHERE id = %s AND user_id = %s", (video_id, user_id))
            else:
                cur.execute("DELETE FROM videos WHERE user_id = %s", (user_id,))
            deleted = cur.rowcount
            conn.commit()
            return deleted
    except Exception as e:
        conn.rollback()
        print(f"删除 chunks/videos 失败: {e}")
        return 0
    finally:
        conn.close()


def get_task_status(user_id: str, task_id: str) -> Optional[Dict]:
    """获取任务状态（video_id = task_id）"""
    conn = _get_conn()
    if not conn:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, status, progress, message FROM videos WHERE user_id = %s AND id::text = %s",
                (user_id, task_id),
            )
            row = cur.fetchone()
            if row:
                return {
                    "task_id": str(row["id"]),
                    "status": row["status"],
                    "progress": row["progress"],
                    "message": row["message"] or "",
                }
        return None
    finally:
        conn.close()
