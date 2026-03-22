from __future__ import annotations

from backend.core.settings import get_settings

_settings = get_settings()


class Config:
    BASE_DIR = str(_settings.base_dir)
    DASHSCOPE_API_KEY = _settings.model_dashscope_api_key
    DASHSCOPE_BASE_URL = _settings.model_dashscope_base_url
    EMBEDDING_MODEL = _settings.model_embedding_model
    MULTIMODAL_EMBEDDING_MODEL = _settings.model_multimodal_embedding_model
    VLM_MODEL = _settings.model_vlm_model
    ASR_MODEL = _settings.model_asr_model
    FRAME_INTERVAL_SECONDS = _settings.video_frame_interval_seconds
    MAX_FRAMES_PER_VIDEO = _settings.video_max_frames
    EMBEDDING_DIMENSION = _settings.search_embedding_dimension
    TOP_K_RESULTS = _settings.search_top_k
    MODELS_CACHE_DIR = str(_settings.models_cache_dir)
    WHISPER_MODEL_SIZE = _settings.model_whisper_size
    CHINESE_CLIP_MODEL = _settings.model_chinese_clip_name
    DATA_DIR = str(_settings.data_dir)
    VIDEOS_DIR = str(_settings.videos_dir)
    INDEX_DIR = str(_settings.index_dir)
    TEMP_DIR = str(_settings.temp_dir)
    EXPORTS_DIR = str(_settings.exports_dir)
    MONITOR_DB_PATH = str(_settings.monitor_sqlite_path)
    JWT_SECRET = _settings.auth_jwt_secret
    JWT_ALGORITHM = _settings.auth_jwt_algorithm
    JWT_EXPIRE_HOURS = _settings.auth_jwt_expire_hours
    ALLOW_TEST_LOGIN_BYPASS = _settings.auth_enable_test_login_bypass

    @classmethod
    def get_user_dirs(cls, user_id: str):
        return {name: str(path) for name, path in _settings.get_user_dirs(user_id).items()}

    @classmethod
    def ensure_user_dirs(cls, user_id: str):
        _settings.ensure_user_dirs(user_id)

    @classmethod
    def ensure_dirs(cls):
        _settings.ensure_dirs()


def use_postgres() -> bool:
    return _settings.use_postgres


def use_qdrant() -> bool:
    return _settings.use_qdrant
