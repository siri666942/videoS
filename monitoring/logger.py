"""
监控日志记录模块
log_stage: 记录各阶段操作（同步写入，SQLite 写入较快）
"""
import uuid
import json
from datetime import datetime

from monitoring.db import get_conn

MAX_ERROR_DETAIL_LEN = 2000


def log_stage(
    trace_id: str,
    op_type: str,
    stage: str,
    stage_order: int = 0,
    status: str = "success",
    duration_ms: int = None,
    message: str = None,
    error_detail: str = None,
    user_id: str = None,
    username: str = None,
    extra: dict = None,
):
    """
    记录操作阶段日志
    :param trace_id: 追踪ID，同一次请求/任务共用
    :param op_type: upload | search | login | register | task_status | export_clip
    :param stage: 具体阶段，如 asr, embedding, faiss_search
    :param stage_order: 阶段顺序
    :param status: success | failed
    :param duration_ms: 耗时(毫秒)
    :param message: 成功时的简短说明
    :param error_detail: 失败时的异常信息
    :param user_id: 用户ID
    :param username: 用户名
    :param extra: 扩展字段 dict，会转为 JSON 存储
    """
    if error_detail and len(error_detail) > MAX_ERROR_DETAIL_LEN:
        error_detail = error_detail[:MAX_ERROR_DETAIL_LEN] + "..."
    extra_str = json.dumps(extra, ensure_ascii=False) if extra else None
    row_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO operation_logs
            (id, trace_id, created_at, op_type, stage, stage_order,
             user_id, username, status, duration_ms, message, error_detail, extra)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row_id,
                trace_id,
                created_at,
                op_type,
                stage,
                stage_order,
                user_id,
                username,
                status,
                duration_ms,
                message,
                error_detail,
                extra_str,
            ),
        )
        conn.commit()
    finally:
        conn.close()
