"""
监控数据库模块
表结构、初始化、连接管理
"""
import os
import sqlite3

from backend.core.config import Config

MONITOR_DB_PATH = Config.MONITOR_DB_PATH


def init_monitor_db():
    """初始化监控表"""
    os.makedirs(os.path.dirname(MONITOR_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(MONITOR_DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS operation_logs (
            id TEXT PRIMARY KEY,
            trace_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            op_type TEXT NOT NULL,
            stage TEXT NOT NULL,
            stage_order INTEGER DEFAULT 0,
            user_id TEXT,
            username TEXT,
            status TEXT NOT NULL,
            duration_ms INTEGER,
            message TEXT,
            error_detail TEXT,
            extra TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_trace ON operation_logs(trace_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_created ON operation_logs(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_op_stage ON operation_logs(op_type, stage)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON operation_logs(status)")
    conn.commit()
    conn.close()


def get_conn():
    """获取监控数据库连接"""
    conn = sqlite3.connect(MONITOR_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
