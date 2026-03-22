from __future__ import annotations

from backend.infrastructure.monitoring.operation_logs import OperationLogService


class AdminService:
    def __init__(self, operation_logs: OperationLogService):
        self.operation_logs = operation_logs

    def get_stats(self) -> dict:
        return self.operation_logs.get_stats()

    def get_logs(self, **filters) -> dict:
        return self.operation_logs.get_logs(**filters)

    def get_trace(self, trace_id: str) -> dict:
        return self.operation_logs.get_trace(trace_id)

    def get_failures(self, stage: str | None = None, op_type: str | None = None, limit: int = 100) -> dict:
        return self.operation_logs.get_failures(stage=stage, op_type=op_type, limit=limit)
