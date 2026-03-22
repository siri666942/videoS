from __future__ import annotations

from functools import lru_cache

from backend.application.admin_service import AdminService
from backend.application.auth_service import AuthService
from backend.application.content_service import ContentService
from backend.core.security import TokenManager
from backend.core.settings import get_settings
from backend.infrastructure.auth.sqlite_user_repository import SQLiteUserRepository
from backend.infrastructure.monitoring.operation_logs import OperationLogService
from backend.infrastructure.providers.providers import ProviderRegistry
from backend.infrastructure.repositories.metadata_repository import MetadataRepository
from backend.infrastructure.storage.vector_store_factory import VectorStoreFactory
from backend.infrastructure.tasks.task_store import HybridTaskStore


class Container:
    def __init__(self):
        self.settings = get_settings()
        self.user_repository = SQLiteUserRepository(self.settings)
        self.metadata_repository = MetadataRepository(self.settings)
        self.task_store = HybridTaskStore(self.metadata_repository)
        self.provider_registry = ProviderRegistry(self.settings)
        self.vector_store_factory = VectorStoreFactory(self.settings)
        self.operation_logs = OperationLogService(self.settings)
        self.token_manager = TokenManager(self.settings)
        self.auth_service = AuthService(
            settings=self.settings,
            user_repository=self.user_repository,
            token_manager=self.token_manager,
            operation_logs=self.operation_logs,
        )
        self.content_service = ContentService(
            settings=self.settings,
            auth_service=self.auth_service,
            metadata_repository=self.metadata_repository,
            task_store=self.task_store,
            provider_registry=self.provider_registry,
            vector_store_factory=self.vector_store_factory,
            operation_logs=self.operation_logs,
        )
        self.admin_service = AdminService(self.operation_logs)

    def initialize(self) -> None:
        self.settings.ensure_dirs()
        self.user_repository.init_schema()
        self.metadata_repository.init_schema()
        self.operation_logs.init_schema()


@lru_cache(maxsize=1)
def get_container() -> Container:
    return Container()
