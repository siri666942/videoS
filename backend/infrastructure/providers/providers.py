from __future__ import annotations

from backend.processing.chunker import ContentChunker
from backend.processing.video_processor import VideoProcessor

from backend.core.settings import Settings


class ProviderRegistry:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._embedding_model = None
        self._asr_model = None
        self._vlm_model = None
        self._chunker = None

    def get_embedding_model(self):
        if self._embedding_model is None:
            from backend.models.embedding import EmbeddingModel

            self._embedding_model = EmbeddingModel()
        return self._embedding_model

    def get_asr_model(self):
        if self._asr_model is None:
            from backend.models.asr import ASRModel

            self._asr_model = ASRModel()
        return self._asr_model

    def get_vlm_model(self):
        if self._vlm_model is None:
            from backend.models.vlm import VLMModel

            self._vlm_model = VLMModel()
        return self._vlm_model

    def get_video_processor(self, temp_dir=None) -> VideoProcessor:
        return VideoProcessor(temp_dir=temp_dir or str(self.settings.temp_dir))

    def get_chunker(self) -> ContentChunker:
        if self._chunker is None:
            self._chunker = ContentChunker()
        return self._chunker
