"""
语音识别模型封装
始终优先本地 faster-whisper，失败则回退阿里云 Paraformer API
"""
import os
from typing import List, Optional
from dataclasses import dataclass

import dashscope
from dashscope.audio.asr import Transcription

from backend.core.config import Config


@dataclass
class TranscriptionSegment:
    """转录片段数据类"""
    text: str
    start_time: float
    end_time: float


@dataclass
class TranscriptionResult:
    """转录结果数据类"""
    segments: List[TranscriptionSegment]
    full_text: str
    duration: float


class ASRModel:
    """
    语音识别模型类
    始终先走本地 faster-whisper，失败则回退 Paraformer API
    """

    def __init__(self):
        dashscope.api_key = Config.DASHSCOPE_API_KEY
        self.model = Config.ASR_MODEL
        self._whisper_model = None

    def _load_whisper(self):
        """懒加载 faster-whisper"""
        if self._whisper_model is not None:
            return self._whisper_model
        from faster_whisper import WhisperModel
        import torch

        download_root = os.path.join(Config.MODELS_CACHE_DIR, "whisper")
        os.makedirs(download_root, exist_ok=True)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        self._whisper_model = WhisperModel(
            Config.WHISPER_MODEL_SIZE,
            device=device,
            compute_type=compute_type,
            download_root=download_root,
        )
        return self._whisper_model

    def _transcribe_local(self, audio_path: str) -> TranscriptionResult:
        """本地 faster-whisper 转录"""
        model = self._load_whisper()
        segments_iter, info = model.transcribe(
            audio_path, language="zh", vad_filter=True
        )
        segments_list = list(segments_iter)
        segs = []
        full_parts = []
        total_duration = 0.0
        for s in segments_list:
            if s.text.strip():
                segs.append(
                    TranscriptionSegment(
                        text=s.text.strip(),
                        start_time=s.start,
                        end_time=s.end,
                    )
                )
                full_parts.append(s.text.strip())
                total_duration = max(total_duration, s.end)
        duration = getattr(info, "duration", None) or total_duration
        return TranscriptionResult(
            segments=segs,
            full_text=" ".join(full_parts),
            duration=duration,
        )

    def _transcribe_api(self, audio_path: str) -> TranscriptionResult:
        """API Paraformer 转录"""
        if not Config.DASHSCOPE_API_KEY:
            raise RuntimeError(
                "API 回退需要配置 DASHSCOPE_API_KEY，请在 .env 中设置或导出环境变量"
            )
        task_response = Transcription.async_call(
            model=self.model,
            file_urls=[f"file://{os.path.abspath(audio_path)}"],
            language_hints=["zh", "en"],
        )
        transcription_response = Transcription.wait(
            task=task_response.output.task_id
        )
        return self._parse_response(transcription_response)

    def transcribe_file(self, audio_path: str) -> TranscriptionResult:
        """
        转录音频文件，先本地再 API
        
        Args:
            audio_path: 音频文件路径（支持 mp3, wav, m4a 等）
        """
        try:
            return self._transcribe_local(audio_path)
        except Exception as e:
            print(f"[ASR] 本地失败，回退 API: {e}")
            return self._transcribe_api(audio_path)

    def transcribe_file_sync(self, audio_path: str) -> TranscriptionResult:
        """同步转录（短音频），先本地再 API"""
        try:
            return self._transcribe_local(audio_path)
        except Exception as e:
            print(f"[ASR] 本地失败，回退 API: {e}")
            from dashscope.audio.asr import Recognition

            recognition = Recognition(
                model="paraformer-realtime-v2",
                format="wav",
                sample_rate=16000,
                callback=None,
            )
            result = recognition.call(audio_path)
            if result.status_code == 200:
                return self._parse_recognition_result(result)
            raise Exception(f"ASR识别失败: {result.message}")

    def _parse_response(self, response) -> TranscriptionResult:
        """解析异步 API 响应"""
        segments = []
        full_text_parts = []
        total_duration = 0.0
        if response.status_code != 200:
            raise Exception(f"转录失败: {response.message}")
        results = response.output.get("results", [])
        for result in results:
            transcription_url = result.get("transcription_url")
            if transcription_url:
                import requests
                detail_response = requests.get(transcription_url)
                detail_data = detail_response.json()
                transcripts = detail_data.get("transcripts", [])
                for transcript in transcripts:
                    sentences = transcript.get("sentences", [])
                    for sentence in sentences:
                        text = sentence.get("text", "")
                        start = sentence.get("begin_time", 0) / 1000.0
                        end = sentence.get("end_time", 0) / 1000.0
                        if text.strip():
                            segments.append(
                                TranscriptionSegment(
                                    text=text.strip(),
                                    start_time=start,
                                    end_time=end,
                                )
                            )
                            full_text_parts.append(text.strip())
                            total_duration = max(total_duration, end)
        return TranscriptionResult(
            segments=segments,
            full_text=" ".join(full_text_parts),
            duration=total_duration,
        )

    def _parse_recognition_result(self, result) -> TranscriptionResult:
        """解析同步 API 响应"""
        segments = []
        full_text = ""
        if hasattr(result, "output") and result.output:
            sentence = result.output.get("sentence", {})
            text = sentence.get("text", "")
            begin_time = sentence.get("begin_time", 0) / 1000.0
            end_time = sentence.get("end_time", 0) / 1000.0
            if text.strip():
                segments.append(
                    TranscriptionSegment(
                        text=text.strip(),
                        start_time=begin_time,
                        end_time=end_time,
                    )
                )
                full_text = text.strip()
        return TranscriptionResult(
            segments=segments,
            full_text=full_text,
            duration=segments[-1].end_time if segments else 0.0,
        )


if __name__ == "__main__":
    model = ASRModel()
    print("ASR模型初始化成功")
    print(f"API 模型: {model.model}")
    print("\n使用示例:")
    print('result = model.transcribe_file("path/to/audio.wav")')
    print('print(result.full_text)')
