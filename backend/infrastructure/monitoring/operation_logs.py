from __future__ import annotations

from datetime import datetime, timedelta

from backend.core.settings import Settings


class OperationLogService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def init_schema(self) -> None:
        if not self.settings.monitor_enabled:
            return
        from backend.monitoring import init_monitor_db

        init_monitor_db()

    def log_stage(self, *args, **kwargs) -> None:
        if not self.settings.monitor_enabled:
            return
        from backend.monitoring import log_stage

        log_stage(*args, **kwargs)

    def _get_conn(self):
        from backend.monitoring import get_conn

        return get_conn()

    def get_stats(self) -> dict:
        conn = self._get_conn()
        try:
            now = datetime.utcnow()
            today = now.strftime("%Y-%m-%d")
            week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")

            def q(sql, args=()):
                return conn.execute(sql, args).fetchall()

            today_upload = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'upload' AND stage != 'request'",
                (today + "T00:00:00",),
            )[0][0]
            today_search = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'search' AND stage IN ('embedding','faiss_search')",
                (today + "T00:00:00",),
            )[0][0]
            today_failed = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND status = 'failed'",
                (today + "T00:00:00",),
            )[0][0]

            week_upload = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'upload' AND stage != 'request'",
                (week_ago + "T00:00:00",),
            )[0][0]
            week_search = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND op_type = 'search' AND stage IN ('embedding','faiss_search')",
                (week_ago + "T00:00:00",),
            )[0][0]
            week_failed = q(
                "SELECT COUNT(*) FROM operation_logs WHERE created_at >= ? AND status = 'failed'",
                (week_ago + "T00:00:00",),
            )[0][0]
            stage_failures = q(
                "SELECT op_type, stage, COUNT(*) as cnt FROM operation_logs "
                "WHERE status = 'failed' AND created_at >= ? GROUP BY op_type, stage ORDER BY cnt DESC",
                (week_ago + "T00:00:00",),
            )
            failures_by_stage = [{"op_type": row[0], "stage": row[1], "count": row[2]} for row in stage_failures]
            return {
                "today": {"upload": today_upload, "search": today_search, "failed": today_failed},
                "week": {"upload": week_upload, "search": week_search, "failed": week_failed},
                "failures_by_stage": failures_by_stage,
            }
        finally:
            conn.close()

    def get_logs(
        self,
        op_type: str | None = None,
        status: str | None = None,
        username: str | None = None,
        since: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        conn = self._get_conn()
        try:
            conditions, args = ["1=1"], []
            if op_type:
                conditions.append("op_type = ?")
                args.append(op_type)
            if status:
                conditions.append("status = ?")
                args.append(status)
            if username:
                conditions.append("username LIKE ?")
                args.append(f"%{username}%")
            if since:
                conditions.append("created_at >= ?")
                args.append(since)
            where = " AND ".join(conditions)
            total = conn.execute(f"SELECT COUNT(*) FROM operation_logs WHERE {where}", args).fetchone()[0]
            offset = (page - 1) * page_size
            rows = conn.execute(
                f"SELECT id, trace_id, created_at, op_type, stage, stage_order, user_id, username, "
                f"status, duration_ms, message, error_detail, extra FROM operation_logs WHERE {where} "
                f"ORDER BY created_at DESC LIMIT ? OFFSET ?",
                args + [page_size, offset],
            ).fetchall()
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "logs": [
                    {
                        "id": row[0],
                        "trace_id": row[1],
                        "created_at": row[2],
                        "op_type": row[3],
                        "stage": row[4],
                        "stage_order": row[5],
                        "user_id": row[6],
                        "username": row[7],
                        "status": row[8],
                        "duration_ms": row[9],
                        "message": row[10],
                        "error_detail": row[11],
                        "extra": row[12],
                    }
                    for row in rows
                ],
            }
        finally:
            conn.close()

    def get_trace(self, trace_id: str) -> dict:
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT id, trace_id, created_at, op_type, stage, stage_order, user_id, username, "
                "status, duration_ms, message, error_detail, extra FROM operation_logs "
                "WHERE trace_id = ? ORDER BY stage_order, created_at",
                (trace_id,),
            ).fetchall()
            return {
                "trace_id": trace_id,
                "stages": [
                    {
                        "id": row[0],
                        "trace_id": row[1],
                        "created_at": row[2],
                        "op_type": row[3],
                        "stage": row[4],
                        "stage_order": row[5],
                        "user_id": row[6],
                        "username": row[7],
                        "status": row[8],
                        "duration_ms": row[9],
                        "message": row[10],
                        "error_detail": row[11],
                        "extra": row[12],
                    }
                    for row in rows
                ],
            }
        finally:
            conn.close()

    def get_failures(self, stage: str | None = None, op_type: str | None = None, limit: int = 100) -> dict:
        conn = self._get_conn()
        try:
            conditions, args = ["status = 'failed'"], []
            if stage:
                conditions.append("stage = ?")
                args.append(stage)
            if op_type:
                conditions.append("op_type = ?")
                args.append(op_type)
            where = " AND ".join(conditions)
            rows = conn.execute(
                f"SELECT id, trace_id, created_at, op_type, stage, username, message, error_detail "
                f"FROM operation_logs WHERE {where} ORDER BY created_at DESC LIMIT ?",
                args + [limit],
            ).fetchall()
            return {
                "failures": [
                    {
                        "id": row[0],
                        "trace_id": row[1],
                        "created_at": row[2],
                        "op_type": row[3],
                        "stage": row[4],
                        "username": row[5],
                        "message": row[6],
                        "error_detail": row[7],
                    }
                    for row in rows
                ]
            }
        finally:
            conn.close()
