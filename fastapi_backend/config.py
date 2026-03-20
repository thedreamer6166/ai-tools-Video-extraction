"""
配置管理模块 - 使用 pydantic-settings 统一管理环境变量
"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置，从 .env 文件或环境变量中读取"""

    # LLM 大模型配置
    llm_api_key: str = Field(default="", description="LLM API Key")
    llm_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="LLM API Base URL"
    )
    llm_primary_model: str = Field(
        default="qwen-max-latest",
        description="主力 LLM 模型"
    )
    llm_fallback_model: str = Field(
        default="qwen3-235b-a22b",
        description="降级备选 LLM 模型"
    )

    # ASR 语音识别配置
    asr_provider: str = Field(default="dashscope", description="ASR 服务商")
    asr_api_key: str = Field(default="", description="ASR API Key (DashScope)")
    asr_model: str = Field(default="paraformer-v1", description="ASR 模型名称")

    # 阿里云 OSS 配置（用于上传音频给 ASR）
    oss_access_key_id: str = Field(default="", description="OSS AccessKey ID")
    oss_access_key_secret: str = Field(default="", description="OSS AccessKey Secret")
    oss_bucket: str = Field(default="", description="OSS Bucket 名称")
    oss_endpoint: str = Field(default="oss-cn-beijing.aliyuncs.com", description="OSS Endpoint")

    # yt-dlp 配置
    ytdlp_path: str = Field(default="yt-dlp", description="yt-dlp 可执行文件路径")
    ffmpeg_path: str = Field(default="ffmpeg", description="ffmpeg 可执行文件路径")
    ytdlp_proxy: str = Field(default="", description="下载代理地址")
    ytdlp_timeout: int = Field(default=120, description="下载超时秒数")
    audio_output_dir: str = Field(default="./downloads", description="音频输出目录")

    # 服务配置
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """获取应用配置单例"""
    return Settings()
