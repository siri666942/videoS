"""
内容分段器模块
将视频的语音转录和画面描述组织成可检索的片段
"""
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from backend.core.config import Config
from backend.models.asr import TranscriptionResult, TranscriptionSegment
from backend.processing.video_processor import ProcessedVideo, ExtractedFrame


@dataclass
class ContentChunk:
    """
    内容片段数据类
    表示一个可检索的视频片段
    """
    video_name: str          # 视频文件名
    video_path: str          # 视频文件路径
    start_time: float        # 开始时间（秒）
    end_time: float          # 结束时间（秒）
    content_type: str        # 内容类型: "audio" 或 "visual"
    text: str                # 文本内容（转录文本或画面描述）
    metadata: Dict[str, Any] = field(default_factory=dict)  # 额外元数据
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式，便于存储
        
        # 注意：Python的字典(dict)类似于Java的HashMap，
        # 但Python字典的键可以是任何不可变类型，值可以是任意类型
        """
        return {
            "video_name": self.video_name,
            "video_path": self.video_path,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "content_type": self.content_type,
            "text": self.text,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContentChunk":
        """
        从字典创建ContentChunk对象
        
        # 注意：@classmethod是类方法装饰器，类似于Java的静态工厂方法
        """
        return cls(
            video_name=data["video_name"],
            video_path=data["video_path"],
            start_time=data["start_time"],
            end_time=data["end_time"],
            content_type=data["content_type"],
            text=data["text"],
            metadata=data.get("metadata", {})
        )
    
    def get_display_time(self) -> str:
        """
        获取用于显示的时间格式
        
        Returns:
            格式化的时间字符串，如 "01:23 - 01:45"
        """
        def format_time(seconds: float) -> str:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes:02d}:{secs:02d}"
        
        return f"{format_time(self.start_time)} - {format_time(self.end_time)}"


class ContentChunker:
    """
    内容分段器类
    负责将视频处理结果和转录/描述结果组织成统一的内容片段
    """
    
    def __init__(self):
        """初始化分段器"""
        pass
    
    def create_audio_chunks(
        self, 
        processed_video: ProcessedVideo,
        transcription: TranscriptionResult
    ) -> List[ContentChunk]:
        """
        从语音转录创建内容片段
        
        Args:
            processed_video: 处理后的视频信息
            transcription: 语音转录结果
            
        Returns:
            ContentChunk列表
        """
        chunks = []
        
        for segment in transcription.segments:
            chunk = ContentChunk(
                video_name=processed_video.video_name,
                video_path=processed_video.video_path,
                start_time=segment.start_time,
                end_time=segment.end_time,
                content_type="audio",
                text=segment.text,
                metadata={
                    "source": "asr",
                    "duration": processed_video.duration
                }
            )
            chunks.append(chunk)
        
        return chunks
    
    def create_visual_chunks(
        self,
        processed_video: ProcessedVideo,
        frame_descriptions: List[Dict[str, Any]]
    ) -> List[ContentChunk]:
        """
        从画面描述创建内容片段
        
        Args:
            processed_video: 处理后的视频信息
            frame_descriptions: 帧描述列表，每项包含 frame 和 description
            
        Returns:
            ContentChunk列表
        """
        chunks = []
        
        for i, item in enumerate(frame_descriptions):
            frame: ExtractedFrame = item["frame"]
            description: str = item["description"]
            
            # 计算时间范围（当前帧到下一帧之间）
            start_time = frame.timestamp
            if i + 1 < len(frame_descriptions):
                end_time = frame_descriptions[i + 1]["frame"].timestamp
            else:
                # 最后一帧，使用视频结束时间
                end_time = processed_video.duration
            
            chunk = ContentChunk(
                video_name=processed_video.video_name,
                video_path=processed_video.video_path,
                start_time=start_time,
                end_time=end_time,
                content_type="visual",
                text=description,
                metadata={
                    "source": "multimodal",
                    "frame_path": frame.image_path,
                    "frame_index": frame.frame_index,
                    "duration": processed_video.duration
                }
            )
            chunks.append(chunk)
        
        return chunks
    
    def merge_chunks(
        self,
        audio_chunks: List[ContentChunk],
        visual_chunks: List[ContentChunk]
    ) -> List[ContentChunk]:
        """
        合并音频和视觉内容片段
        按时间顺序排列
        
        Args:
            audio_chunks: 音频内容片段列表
            visual_chunks: 视觉内容片段列表
            
        Returns:
            合并后的ContentChunk列表
        """
        all_chunks = audio_chunks + visual_chunks
        
        # 按开始时间排序
        all_chunks.sort(key=lambda x: x.start_time)
        
        return all_chunks
    
    def create_combined_chunks(
        self,
        audio_chunks: List[ContentChunk],
        visual_chunks: List[ContentChunk],
        time_window: float = 5.0
    ) -> List[ContentChunk]:
        """
        创建组合内容片段
        将时间上接近的音频和视觉描述合并为一个片段
        
        Args:
            audio_chunks: 音频内容片段列表
            visual_chunks: 视觉内容片段列表
            time_window: 时间窗口（秒），在此范围内的内容会被合并
            
        Returns:
            组合后的ContentChunk列表
        """
        if not audio_chunks and not visual_chunks:
            return []
        
        # 获取视频信息（从任意一个chunk获取）
        sample_chunk = audio_chunks[0] if audio_chunks else visual_chunks[0]
        video_name = sample_chunk.video_name
        video_path = sample_chunk.video_path
        duration = sample_chunk.metadata.get("duration", 0)
        
        combined_chunks = []
        
        # 按时间窗口划分
        current_time = 0.0
        while current_time < duration:
            window_end = min(current_time + time_window, duration)
            
            # 收集该时间窗口内的所有内容
            texts = []
            
            # 收集音频内容
            for chunk in audio_chunks:
                if chunk.start_time >= current_time and chunk.start_time < window_end:
                    texts.append(f"[语音] {chunk.text}")
            
            # 收集视觉内容
            for chunk in visual_chunks:
                if chunk.start_time >= current_time and chunk.start_time < window_end:
                    texts.append(f"[画面] {chunk.text}")
            
            if texts:
                combined_text = "\n".join(texts)
                combined_chunk = ContentChunk(
                    video_name=video_name,
                    video_path=video_path,
                    start_time=current_time,
                    end_time=window_end,
                    content_type="combined",
                    text=combined_text,
                    metadata={
                        "source": "combined",
                        "duration": duration
                    }
                )
                combined_chunks.append(combined_chunk)
            
            current_time = window_end
        
        return combined_chunks


# 测试代码
if __name__ == "__main__":
    chunker = ContentChunker()
    
    print("内容分段器初始化成功")
    print("\n使用示例:")
    print("# 创建音频片段")
    print("audio_chunks = chunker.create_audio_chunks(processed_video, transcription)")
    print("\n# 创建视觉片段")
    print("visual_chunks = chunker.create_visual_chunks(processed_video, frame_descriptions)")
    print("\n# 合并片段")
    print("all_chunks = chunker.merge_chunks(audio_chunks, visual_chunks)")
