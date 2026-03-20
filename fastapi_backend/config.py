"""
Application settings loaded from environment variables or .env.
"""

import os
from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings


def _default_backend_port() -> int:
    port = os.getenv("PORT") or os.getenv("BACKEND_PORT") or "8000"
    return int(port)


class Settings(BaseSettings):
    """Centralized application settings."""

    llm_api_key: str = Field(default="", description="LLM API key")
    llm_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="LLM API base URL",
    )
    llm_primary_model: str = Field(default="qwen-max-latest")
    llm_fallback_model: str = Field(default="qwen3-235b-a22b")

    asr_provider: str = Field(default="dashscope")
    asr_api_key: str = Field(default="", description="ASR API key")
    asr_model: str = Field(default="paraformer-v1")

    oss_access_key_id: str = Field(default="")
    oss_access_key_secret: str = Field(default="")
    oss_bucket: str = Field(default="")
    oss_endpoint: str = Field(default="oss-cn-beijing.aliyuncs.com")

    ytdlp_path: str = Field(default="yt-dlp")
    ffmpeg_path: str = Field(default="ffmpeg")
    ytdlp_proxy: str = Field(default="")
    ytdlp_timeout: int = Field(default=120)
    audio_output_dir: str = Field(default="./downloads")

    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(
        default_factory=_default_backend_port,
        validation_alias=AliasChoices("PORT", "BACKEND_PORT"),
    )
    allowed_origins: str = Field(
        default="http://localhost:5174,http://127.0.0.1:5174"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def cors_origins(self) -> list[str]:
        origins = [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
        return origins or ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
