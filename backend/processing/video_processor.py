"""
视频处理模块
负责从视频中提取音频和关键帧
"""
import os
import cv2
import tempfile
from typing import List, Tuple, Optional
from dataclasses import dataclass
# moviepy 2.x 使用新的导入方式
# 注意：Python的导入方式与Java不同，可以使用from...import导入特定的类/函数
from moviepy import VideoFileClip

from backend.core.config import Config


@dataclass
class ExtractedFrame:
    """
    提取的视频帧数据类
    """
    image_path: str      # 帧图片保存路径
    timestamp: float     # 帧在视频中的时间戳（秒）
    frame_index: int     # 帧序号


@dataclass
class ProcessedVideo:
    """
    处理后的视频数据类
    """
    video_name: str              # 视频文件名
    video_path: str              # 视频文件路径
    audio_path: Optional[str]    # 提取的音频文件路径（可能没有音频）
    frames: List[ExtractedFrame] # 提取的关键帧列表
    duration: float              # 视频时长（秒）
    fps: float                   # 视频帧率


class VideoProcessor:
    """
    视频处理器类
    负责从视频中提取音频轨道和关键帧图片
    """
    
    def __init__(
        self, 
        frame_interval: float = None,
        max_frames: int = None,
        temp_dir: str = None
    ):
        """
        初始化视频处理器
        
        Args:
            frame_interval: 帧提取间隔（秒），默认使用配置值
            max_frames: 最大提取帧数，默认使用配置值
            temp_dir: 临时文件目录，默认使用配置值
        """
        self.frame_interval = frame_interval or Config.FRAME_INTERVAL_SECONDS
        self.max_frames = max_frames or Config.MAX_FRAMES_PER_VIDEO
        self.temp_dir = temp_dir or Config.TEMP_DIR
        
        # 确保临时目录存在
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def process_video(self, video_path: str) -> ProcessedVideo:
        """
        处理单个视频文件，提取音频和关键帧
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            ProcessedVideo对象
        """
        import uuid
        
        video_name = os.path.basename(video_path)
        
        # 使用UUID作为临时目录名，避免中文路径编码问题
        # 注意：Python处理中文路径时可能会有编码问题，Java中也类似需要处理
        safe_id = str(uuid.uuid4())[:8]
        
        # 创建该视频的临时目录（使用纯英文路径）
        video_temp_dir = os.path.join(self.temp_dir, f"video_{safe_id}")
        os.makedirs(video_temp_dir, exist_ok=True)
        
        # 使用moviepy获取视频信息和提取音频
        video_clip = VideoFileClip(video_path)
        duration = video_clip.duration
        fps = video_clip.fps
        
        # 提取音频（使用安全的文件名）
        audio_path = self._extract_audio(video_clip, video_temp_dir, safe_id)
        
        # 关闭moviepy clip释放资源
        video_clip.close()
        
        # 使用opencv提取关键帧（使用安全的文件名）
        frames = self._extract_frames(video_path, video_temp_dir, safe_id, duration)
        
        return ProcessedVideo(
            video_name=video_name,
            video_path=video_path,
            audio_path=audio_path,
            frames=frames,
            duration=duration,
            fps=fps
        )
    
    def _extract_audio(
        self, 
        video_clip: VideoFileClip, 
        output_dir: str, 
        video_name: str
    ) -> Optional[str]:
        """
        从视频中提取音频
        
        Args:
            video_clip: moviepy的VideoFileClip对象
            output_dir: 输出目录
            video_name: 视频名称（不含扩展名）
            
        Returns:
            音频文件路径，如果视频没有音频则返回None
        """
        if video_clip.audio is None:
            print(f"视频 {video_name} 没有音频轨道")
            return None
        
        audio_path = os.path.join(output_dir, f"{video_name}_audio.wav")
        
        # 提取音频并保存为wav格式
        # fps=16000 是语音识别常用的采样率
        # moviepy 2.x 移除了verbose和logger参数
        video_clip.audio.write_audiofile(
            audio_path, 
            fps=16000,
            nbytes=2,
            codec='pcm_s16le'
        )
        
        print(f"音频已提取到: {audio_path}")
        return audio_path
    
    def _extract_frames(
        self, 
        video_path: str, 
        output_dir: str, 
        video_name: str,
        duration: float
    ) -> List[ExtractedFrame]:
        """
        从视频中提取关键帧
        
        Args:
            video_path: 视频文件路径
            output_dir: 输出目录
            video_name: 视频名称（不含扩展名）
            duration: 视频时长（秒）
            
        Returns:
            ExtractedFrame对象列表
            
        # 注意：Python的列表推导式(List Comprehension)是一种简洁的创建列表的方式，
        # Java中没有直接对应的语法，需要使用循环或Stream API
        """
        frames = []
        
        # 打开视频文件
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # 计算需要提取的帧位置
        frame_interval_in_frames = int(fps * self.frame_interval)
        
        # 计算实际提取的帧数，不超过最大限制
        num_frames_to_extract = min(
            int(duration / self.frame_interval) + 1,
            self.max_frames
        )
        
        print(f"视频 {video_name}: 时长 {duration:.1f}s, FPS {fps:.1f}, 将提取 {num_frames_to_extract} 帧")
        
        frame_index = 0
        current_frame = 0
        
        while frame_index < num_frames_to_extract and current_frame < total_frames:
            # 设置视频位置
            cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
            
            ret, frame = cap.read()
            if not ret:
                break
            
            # 计算时间戳
            timestamp = current_frame / fps
            
            # 保存帧图片
            frame_path = os.path.join(
                output_dir, 
                f"{video_name}_frame_{frame_index:04d}_{timestamp:.2f}s.jpg"
            )
            cv2.imwrite(frame_path, frame)
            
            frames.append(ExtractedFrame(
                image_path=frame_path,
                timestamp=timestamp,
                frame_index=frame_index
            ))
            
            frame_index += 1
            current_frame += frame_interval_in_frames
        
        cap.release()
        
        print(f"已提取 {len(frames)} 帧")
        return frames
    
    def cleanup_temp_files(self, processed_video: ProcessedVideo):
        """
        清理临时文件
        
        Args:
            processed_video: ProcessedVideo对象
        """
        import shutil
        
        # 从音频路径或帧路径获取临时目录
        video_temp_dir = None
        
        if processed_video.audio_path and os.path.exists(processed_video.audio_path):
            video_temp_dir = os.path.dirname(processed_video.audio_path)
        elif processed_video.frames and len(processed_video.frames) > 0:
            video_temp_dir = os.path.dirname(processed_video.frames[0].image_path)
        
        if video_temp_dir and os.path.exists(video_temp_dir):
            shutil.rmtree(video_temp_dir)
            print(f"已清理临时目录: {video_temp_dir}")


# 测试代码
if __name__ == "__main__":
    processor = VideoProcessor()
    
    print("视频处理器初始化成功")
    print(f"帧提取间隔: {processor.frame_interval}秒")
    print(f"最大帧数: {processor.max_frames}")
    print(f"临时目录: {processor.temp_dir}")
    print("\n使用示例:")
    print('result = processor.process_video("path/to/video.mp4")')
    print('print(f"音频: {result.audio_path}")')
    print('print(f"提取了 {len(result.frames)} 帧")')
