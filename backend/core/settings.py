from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _resolve_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


BASE_DIR = _resolve_base_dir()
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="videoS", validation_alias=AliasChoices("APP_NAME"))
    app_env: str = Field(default="development", validation_alias=AliasChoices("APP_ENV"))
    app_host: str = Field(default="127.0.0.1", validation_alias=AliasChoices("APP_HOST"))
    app_port: int = Field(default=8000, validation_alias=AliasChoices("APP_PORT"))
    app_data_dir: str | None = Field(default=None, validation_alias=AliasChoices("APP_DATA_DIR"))
    app_cors_origins: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias=AliasChoices("APP_CORS_ORIGINS"),
    )

    auth_jwt_secret: str = Field(
        default="change-me-in-production",
        validation_alias=AliasChoices("AUTH_JWT_SECRET", "JWT_SECRET"),
    )
    auth_jwt_algorithm: str = Field(
        default="HS256",
        validation_alias=AliasChoices("AUTH_JWT_ALGORITHM"),
    )
    auth_jwt_expire_hours: int = Field(
        default=24,
        validation_alias=AliasChoices("AUTH_JWT_EXPIRE_HOURS"),
    )
    auth_enable_test_login_bypass: bool = Field(
        default=False,
        validation_alias=AliasChoices("AUTH_ENABLE_TEST_LOGIN_BYPASS", "ALLOW_TEST_LOGIN_BYPASS"),
    )

    model_provider_mode: str = Field(
        default="hybrid",
        validation_alias=AliasChoices("MODEL_PROVIDER_MODE"),
    )
    model_dashscope_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MODEL_DASHSCOPE_API_KEY", "DASHSCOPE_API_KEY"),
    )
    model_dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        validation_alias=AliasChoices("MODEL_DASHSCOPE_BASE_URL", "DASHSCOPE_BASE_URL"),
    )
    model_embedding_model: str = Field(
        default="text-embedding-v4",
        validation_alias=AliasChoices("MODEL_EMBEDDING_MODEL"),
    )
    model_multimodal_embedding_model: str = Field(
        default="multimodal-embedding-v1",
        validation_alias=AliasChoices("MODEL_MULTIMODAL_EMBEDDING_MODEL"),
    )
    model_vlm_model: str = Field(
        default="qwen-vl-max",
        validation_alias=AliasChoices("MODEL_VLM_MODEL"),
    )
    model_asr_model: str = Field(
        default="paraformer-v2",
        validation_alias=AliasChoices("MODEL_ASR_MODEL"),
    )
    model_cache_dir: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MODEL_CACHE_DIR"),
    )
    model_whisper_size: str = Field(
        default="small",
        validation_alias=AliasChoices("MODEL_WHISPER_SIZE"),
    )
    model_chinese_clip_name: str = Field(
        default="ViT-H-14",
        validation_alias=AliasChoices("MODEL_CHINESE_CLIP_NAME"),
    )

    video_frame_interval_seconds: int = Field(
        default=5,
        validation_alias=AliasChoices("VIDEO_FRAME_INTERVAL_SECONDS"),
    )
    video_max_frames: int = Field(
        default=200,
        validation_alias=AliasChoices("VIDEO_MAX_FRAMES"),
    )
    video_temp_dir: str | None = Field(
        default=None,
        validation_alias=AliasChoices("VIDEO_TEMP_DIR"),
    )

    search_top_k: int = Field(default=10, validation_alias=AliasChoices("SEARCH_TOP_K"))
    search_embedding_dimension: int = Field(
        default=1024,
        validation_alias=AliasChoices("SEARCH_EMBEDDING_DIMENSION"),
    )

    storage_vector_backend: Literal["faiss", "qdrant"] | None = Field(
        default=None,
        validation_alias=AliasChoices("STORAGE_VECTOR_BACKEND"),
    )
    storage_vector_index_dir: str | None = Field(
        default=None,
        validation_alias=AliasChoices("STORAGE_VECTOR_INDEX_DIR"),
    )
    storage_qdrant_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("STORAGE_QDRANT_URL", "QDRANT_URL", "QDRANT_HOST"),
    )
    storage_qdrant_collection_prefix: str = Field(
        default="videos",
        validation_alias=AliasChoices("STORAGE_QDRANT_COLLECTION_PREFIX"),
    )

    db_metadata_backend: Literal["sqlite", "postgres"] | None = Field(
        default=None,
        validation_alias=AliasChoices("DB_METADATA_BACKEND"),
    )
    db_database_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DB_DATABASE_URL", "DATABASE_URL", "POSTGRES_URL"),
    )
    db_sqlite_path: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DB_SQLITE_PATH"),
    )

    monitor_enabled: bool = Field(
        default=True,
        validation_alias=AliasChoices("MONITOR_ENABLED"),
    )
    monitor_db_path: str | None = Field(
        default=None,
        validation_alias=AliasChoices("MONITOR_DB_PATH"),
    )

    @field_validator("app_cors_origins", mode="before")
    @classmethod
    def _parse_origins(cls, value):
        if value is None:
            return ["*"]
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned:
                return ["*"]
            if cleaned.startswith("["):
                import json

                return json.loads(cleaned)
            return [item.strip() for item in cleaned.split(",") if item.strip()]
        return ["*"]

    @property
    def base_dir(self) -> Path:
        return BASE_DIR

    @property
    def data_dir(self) -> Path:
        return Path(self.app_data_dir or (self.base_dir / "data"))

    @property
    def videos_dir(self) -> Path:
        return self.data_dir / "videos"

    @property
    def index_dir(self) -> Path:
        return Path(self.storage_vector_index_dir) if self.storage_vector_index_dir else self.data_dir / "index"

    @property
    def temp_dir(self) -> Path:
        return Path(self.video_temp_dir) if self.video_temp_dir else self.data_dir / "temp"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def models_cache_dir(self) -> Path:
        return Path(self.model_cache_dir) if self.model_cache_dir else self.base_dir / "models_cache"

    @property
    def monitor_sqlite_path(self) -> Path:
        return Path(self.monitor_db_path) if self.monitor_db_path else self.data_dir / "monitor.db"

    @property
    def users_db_path(self) -> Path:
        return Path(self.db_sqlite_path) if self.db_sqlite_path else self.data_dir / "users.db"

    @property
    def use_postgres(self) -> bool:
        if self.db_metadata_backend:
            return self.db_metadata_backend == "postgres"
        return bool(self.db_database_url)

    @property
    def use_qdrant(self) -> bool:
        if self.storage_vector_backend:
            return self.storage_vector_backend == "qdrant"
        return bool(self.storage_qdrant_url)

    def get_user_dirs(self, user_id: str) -> dict[str, Path]:
        safe_id = str(user_id).replace("/", "_").replace("..", "_")
        return {
            "videos": self.videos_dir / safe_id,
            "index": self.index_dir / safe_id,
            "temp": self.temp_dir / safe_id,
            "exports": self.exports_dir / safe_id,
        }

    def ensure_user_dirs(self, user_id: str) -> None:
        for path in self.get_user_dirs(user_id).values():
            path.mkdir(parents=True, exist_ok=True)

    def ensure_dirs(self) -> None:
        for path in (
            self.data_dir,
            self.videos_dir,
            self.index_dir,
            self.temp_dir,
            self.exports_dir,
            self.models_cache_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
        if self.monitor_enabled:
            self.monitor_sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.users_db_path.parent.mkdir(parents=True, exist_ok=True)


def _apply_legacy_env_aliases(settings: Settings) -> None:
    aliases = {
        "JWT_SECRET": settings.auth_jwt_secret,
        "DASHSCOPE_API_KEY": settings.model_dashscope_api_key,
        "DASHSCOPE_BASE_URL": settings.model_dashscope_base_url,
        "DATABASE_URL": settings.db_database_url,
        "QDRANT_URL": settings.storage_qdrant_url,
        "ALLOW_TEST_LOGIN_BYPASS": "true" if settings.auth_enable_test_login_bypass else "false",
    }
    for key, value in aliases.items():
        if value and not os.getenv(key):
            os.environ[key] = str(value)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    _apply_legacy_env_aliases(settings)
    return settings
