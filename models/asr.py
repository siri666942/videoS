"""
语音识别模型封装
使用阿里云百炼 Paraformer 模型进行语音转文字

注意：Paraformer不完全兼容OpenAI格式，需要使用dashscope SDK
但我们保持代码风格一致，提供统一的接口
"""
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# dashscope SDK用于调用Paraformer
import dashscope
from dashscope.audio.asr import Transcription

from config import Config


@dataclass
class TranscriptionSegment:
    """
    转录片段数据类
    
    # 注意：@dataclass是Python的装饰器，类似于Java的Lombok @Data注解，
    # 会自动生成__init__、__repr__等方法
    """
    text: str           # 转录的文本内容
    start_time: float   # 开始时间（秒）
    end_time: float     # 结束时间（秒）


@dataclass  
class TranscriptionResult:
    """转录结果数据类"""
    segments: List[TranscriptionSegment]  # 所有转录片段
    full_text: str                         # 完整文本
    duration: float                        # 音频总时长（秒）


class ASRModel:
    """
    语音识别模型类
    使用阿里云百炼的Paraformer模型进行语音转文字
    """
    
    def __init__(self):
        """初始化dashscope API"""
        dashscope.api_key = Config.DASHSCOPE_API_KEY
        self.model = Config.ASR_MODEL
    
    def transcribe_file(self, audio_path: str) -> TranscriptionResult:
        """
        转录音频文件
        
        Args:
            audio_path: 音频文件路径（支持mp3, wav, m4a等格式）
            
        Returns:
            TranscriptionResult对象，包含分段和完整文本
        """
        # 使用dashscope的Transcription API
        # 这里使用文件转录模式
        task_response = Transcription.async_call(
            model=self.model,
            file_urls=[f"file://{os.path.abspath(audio_path)}"],
            language_hints=["zh", "en"]  # 支持中英文
        )
        
        # 等待转录完成
        transcription_response = Transcription.wait(task=task_response.output.task_id)
        
        # 解析结果
        return self._parse_response(transcription_response)
    
    def transcribe_file_sync(self, audio_path: str) -> TranscriptionResult:
        """
        同步转录音频文件（适用于较短音频）
        使用实时识别API
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            TranscriptionResult对象
        """
        from dashscope.audio.asr import Recognition
        
        # 对于短音频使用同步识别
        recognition = Recognition(
            model='paraformer-realtime-v2',
            format='wav',
            sample_rate=16000,
            callback=None
        )
        
        result = recognition.call(audio_path)
        
        if result.status_code == 200:
            return self._parse_recognition_result(result)
        else:
            raise Exception(f"ASR识别失败: {result.message}")
    
    def _parse_response(self, response) -> TranscriptionResult:
        """
        解析异步转录响应
        
        Args:
            response: dashscope的转录响应对象
            
        Returns:
            TranscriptionResult对象
        """
        segments = []
        full_text_parts = []
        total_duration = 0.0
        
        # 检查响应状态
        if response.status_code != 200:
            raise Exception(f"转录失败: {response.message}")
        
        # 解析transcription_url中的结果
        results = response.output.get("results", [])
        
        for result in results:
            transcription_url = result.get("transcription_url")
            if transcription_url:
                # 获取详细转录结果
                import requests
                detail_response = requests.get(transcription_url)
                detail_data = detail_response.json()
                
                # 解析句子级别的结果
                transcripts = detail_data.get("transcripts", [])
                for transcript in transcripts:
                    sentences = transcript.get("sentences", [])
                    for sentence in sentences:
                        text = sentence.get("text", "")
                        start = sentence.get("begin_time", 0) / 1000.0  # 转换为秒
                        end = sentence.get("end_time", 0) / 1000.0
                        
                        if text.strip():
                            segments.append(TranscriptionSegment(
                                text=text.strip(),
                                start_time=start,
                                end_time=end
                            ))
                            full_text_parts.append(text.strip())
                            total_duration = max(total_duration, end)
        
        return TranscriptionResult(
            segments=segments,
            full_text=" ".join(full_text_parts),
            duration=total_duration
        )
    
    def _parse_recognition_result(self, result) -> TranscriptionResult:
        """
        解析同步识别结果
        
        Args:
            result: Recognition的结果对象
            
        Returns:
            TranscriptionResult对象
        """
        segments = []
        full_text = ""
        
        # 解析sentence级别的结果
        if hasattr(result, 'output') and result.output:
            sentence = result.output.get('sentence', {})
            text = sentence.get('text', '')
            begin_time = sentence.get('begin_time', 0) / 1000.0
            end_time = sentence.get('end_time', 0) / 1000.0
            
            if text.strip():
                segments.append(TranscriptionSegment(
                    text=text.strip(),
                    start_time=begin_time,
                    end_time=end_time
                ))
                full_text = text.strip()
        
        return TranscriptionResult(
            segments=segments,
            full_text=full_text,
            duration=segments[-1].end_time if segments else 0.0
        )


# 测试代码
if __name__ == "__main__":
    model = ASRModel()
    
    print("ASR模型初始化成功")
    print(f"使用模型: {model.model}")
    print("\n使用示例:")
    print('result = model.transcribe_file("path/to/audio.wav")')
    print('print(result.full_text)')
    print('for seg in result.segments:')
    print('    print(f"{seg.start_time:.2f}s - {seg.end_time:.2f}s: {seg.text}")')
