"""
模型封装模块
包含embedding、vlm、asr等API封装
"""
from .embedding import EmbeddingModel
from .vlm import VLMModel
from .asr import ASRModel

__all__ = ["EmbeddingModel", "VLMModel", "ASRModel"]
