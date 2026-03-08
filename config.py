"""
配置管理模块
统一管理API配置和应用参数
"""
import os
from dotenv import load_dotenv

# 加载.env文件中的环境变量
load_dotenv()


class Config:
    """应用配置类"""
    
    # API配置
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
    DASHSCOPE_BASE_URL = os.getenv(
        "DASHSCOPE_BASE_URL", 
        "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    
    # 模型名称
    EMBEDDING_MODEL = "text-embedding-v4"
    VLM_MODEL = "qwen-vl-max"  # 视觉语言模型
    ASR_MODEL = "paraformer-v2"  # 语音识别模型
    
    # 视频处理参数
    FRAME_INTERVAL_SECONDS = 5  # 每隔多少秒提取一帧
    MAX_FRAMES_PER_VIDEO = 200  # 每个视频最多提取多少帧
    
    # 向量数据库参数
    EMBEDDING_DIMENSION = 1024  # text-embedding-v4的向量维度
    TOP_K_RESULTS = 10  # 检索返回的结果数量
    
    # 文件路径
    DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
    VIDEOS_DIR = os.path.join(DATA_DIR, "videos")
    INDEX_DIR = os.path.join(DATA_DIR, "index")
    TEMP_DIR = os.path.join(DATA_DIR, "temp")
    EXPORTS_DIR = os.path.join(DATA_DIR, "exports")

    # 认证
    JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRE_HOURS = 24

    @classmethod
    def get_user_dirs(cls, user_id: str):
        """获取用户专属目录路径"""
        safe_id = str(user_id).replace("/", "_").replace("..", "_")
        return {
            "videos": os.path.join(cls.VIDEOS_DIR, safe_id),
            "index": os.path.join(cls.INDEX_DIR, safe_id),
            "temp": os.path.join(cls.TEMP_DIR, safe_id),
            "exports": os.path.join(cls.EXPORTS_DIR, safe_id),
        }

    @classmethod
    def ensure_user_dirs(cls, user_id: str):
        """确保用户专属目录存在"""
        for path in cls.get_user_dirs(user_id).values():
            os.makedirs(path, exist_ok=True)

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        for dir_path in [cls.DATA_DIR, cls.VIDEOS_DIR, cls.INDEX_DIR, cls.TEMP_DIR, cls.EXPORTS_DIR]:
            os.makedirs(dir_path, exist_ok=True)


# 应用启动时确保目录存在
Config.ensure_dirs()
