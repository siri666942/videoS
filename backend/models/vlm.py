"""
视觉语言模型封装
使用阿里云百炼 Qwen-VL 模型来描述图片内容
"""
import os
import base64
from typing import Optional
from openai import OpenAI
from backend.core.config import Config


class VLMModel:
    """
    视觉语言模型类
    使用OpenAI兼容接口调用阿里云百炼的Qwen-VL模型
    用于描述视频帧的内容
    """
    
    def __init__(self):
        """初始化OpenAI客户端"""
        self.client = OpenAI(
            api_key=Config.DASHSCOPE_API_KEY,
            base_url=Config.DASHSCOPE_BASE_URL
        )
        self.model = Config.VLM_MODEL
    
    def _encode_image_to_base64(self, image_path: str) -> str:
        """
        将图片文件编码为base64字符串
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            base64编码的字符串
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")
    
    def _get_image_media_type(self, image_path: str) -> str:
        """
        根据文件扩展名获取MIME类型
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            MIME类型字符串
        """
        ext = os.path.splitext(image_path)[1].lower()
        media_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp"
        }
        return media_types.get(ext, "image/jpeg")
    
    def describe_image(
        self, 
        image_path: str, 
        prompt: Optional[str] = None
    ) -> str:
        """
        描述图片内容
        
        Args:
            image_path: 图片文件路径
            prompt: 自定义提示词，默认使用通用描述提示
            
        Returns:
            图片内容的文字描述
            
        # 注意：Python中的Optional[str]等同于Java中的@Nullable String，
        # 表示参数可以是str类型或None
        """
        if prompt is None:
            prompt = (
                "请详细描述这张图片中的内容，包括：\n"
                "1. 主要人物或物体\n"
                "2. 场景环境\n"
                "3. 正在发生的动作或事件\n"
                "4. 任何可见的文字或标识\n"
                "请用简洁的中文描述，便于后续检索。"
            )
        
        # 编码图片
        base64_image = self._encode_image_to_base64(image_path)
        media_type = self._get_image_media_type(image_path)
        
        # 构建消息
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{base64_image}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ]
        
        # 调用API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=500
        )
        
        return response.choices[0].message.content
    
    def describe_image_brief(self, image_path: str) -> str:
        """
        简要描述图片内容（用于批量处理时节省token）
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            简短的图片描述
        """
        prompt = "用一两句话简要描述这张图片的主要内容，包括人物、场景和动作。"
        return self.describe_image(image_path, prompt)


# 测试代码
if __name__ == "__main__":
    model = VLMModel()
    
    # 测试需要提供一个实际的图片文件
    # 这里只是展示如何使用
    print("VLM模型初始化成功")
    print(f"使用模型: {model.model}")
    print("\n使用示例:")
    print('description = model.describe_image("path/to/image.jpg")')
    print('brief = model.describe_image_brief("path/to/image.jpg")')
