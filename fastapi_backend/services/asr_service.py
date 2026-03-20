"""
云端 ASR (自动语音识别) 服务
流程：本地音频 → 上传 OSS → DashScope Transcription API → 轮询结果 → 返回文字
"""

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Callable, Optional
from urllib.request import urlopen

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# 轮询参数
ASR_POLL_INTERVAL = 5
ASR_MAX_WAIT = 600  # 10 分钟


# ─────────────────────────────────────────────
# 自定义异常
# ─────────────────────────────────────────────
class AsrError(Exception):
    """ASR 通用错误"""

class AsrTimeoutError(AsrError):
    """ASR 超时"""

class AsrProviderError(AsrError):
    """ASR 服务商返回错误"""


# ─────────────────────────────────────────────
# OSS 上传工具
# ─────────────────────────────────────────────
def _upload_to_oss(local_path: str) -> str:
    """
    将本地文件上传到阿里云 OSS，返回公网 URL。
    文件名使用 UUID 避免冲突。
    """
    import oss2

    auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
    bucket = oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket)

    ext = os.path.splitext(local_path)[1] or ".mp3"
    object_key = f"asr-temp/{uuid.uuid4().hex}{ext}"

    file_size = os.path.getsize(local_path)
    logger.info("开始上传 OSS: %s → %s (%.1f MB)", local_path, object_key, file_size / 1_048_576)

    bucket.put_object_from_file(object_key, local_path)

    oss_url = f"https://{settings.oss_bucket}.{settings.oss_endpoint}/{object_key}"
    logger.info("OSS 上传完成: %s", oss_url)
    return oss_url


def _delete_from_oss(oss_url: str):
    """删除 OSS 上的临时文件"""
    try:
        import oss2
        auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
        bucket = oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket)

        prefix = f"https://{settings.oss_bucket}.{settings.oss_endpoint}/"
        if oss_url.startswith(prefix):
            object_key = oss_url[len(prefix):]
            bucket.delete_object(object_key)
            logger.debug("已清理 OSS 临时文件: %s", object_key)
    except Exception as e:
        logger.warning("清理 OSS 文件失败 (忽略): %s", e)


# ─────────────────────────────────────────────
# DashScope ASR（OSS 上传 → Transcription API）
# ─────────────────────────────────────────────
class DashScopeAsrService:
    """
    流程：
    1. 将本地音频上传到 OSS
    2. 用 OSS URL 调用 DashScope Transcription.async_call
    3. 轮询任务状态
    4. 下载并解析转写结果
    5. 清理 OSS 临时文件
    """

    def __init__(self):
        key = settings.asr_api_key
        if not key or "your_" in key:
            key = settings.llm_api_key
        self.api_key = key
        self.model = settings.asr_model

        import dashscope
        dashscope.api_key = self.api_key
        logger.info("DashScope ASR 初始化: model=%s", self.model)

    async def transcribe(
        self,
        audio_file_path: str,
        language: str = "zh",
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> str:
        from dashscope.audio.asr import Transcription

        oss_url = None
        try:
            # ── 步骤 1: 上传到 OSS ──
            if progress_callback:
                progress_callback(36, "正在上传音频到云端...")

            oss_url = await asyncio.to_thread(_upload_to_oss, audio_file_path)

            # ── 步骤 2: 提交 ASR 任务 ──
            if progress_callback:
                progress_callback(42, "正在提交语音识别任务...")

            def submit():
                return Transcription.async_call(
                    model=self.model,
                    file_urls=[oss_url],
                    language_hints=[language],
                )

            response = await asyncio.to_thread(submit)

            if response.status_code != 200:
                msg = getattr(response, 'message', str(response))
                raise AsrProviderError(f"提交 ASR 任务失败: {msg}")

            task_id = response.output.get("task_id")
            logger.info("ASR 任务已提交, task_id=%s, model=%s", task_id, self.model)

            # ── 步骤 3: 轮询结果 ──
            transcript = await self._poll_task(task_id, progress_callback)
            return transcript

        finally:
            # 清理 OSS 临时文件
            if oss_url:
                await asyncio.to_thread(_delete_from_oss, oss_url)

    async def _poll_task(
        self,
        task_id: str,
        progress_callback: Optional[Callable],
    ) -> str:
        from dashscope.audio.asr import Transcription

        elapsed = 0
        progress_val = 45

        while elapsed < ASR_MAX_WAIT:
            await asyncio.sleep(ASR_POLL_INTERVAL)
            elapsed += ASR_POLL_INTERVAL

            def check():
                return Transcription.fetch(task=task_id)

            response = await asyncio.to_thread(check)

            if response.status_code != 200:
                raise AsrProviderError(f"查询 ASR 任务失败: {response.message}")

            status = response.output.get("task_status")
            logger.debug("ASR 任务 %s 状态: %s (已等待 %ds)", task_id, status, elapsed)

            if status == "SUCCEEDED":
                results = response.output.get("results", [])
                transcript = await self._fetch_transcript(results)
                if progress_callback:
                    progress_callback(65, "语音识别完成")
                return transcript

            if status in ("FAILED", "CANCELED"):
                detail = response.output
                raise AsrProviderError(f"ASR 任务失败: {detail}")

            progress_val = min(60, progress_val + 2)
            if progress_callback:
                progress_callback(progress_val, f"语音识别中...（已等待 {elapsed}s）")

        raise AsrTimeoutError(f"ASR 任务超时（超过 {ASR_MAX_WAIT} 秒）")

    async def _fetch_transcript(self, results: list) -> str:
        """下载并合并所有转写结果 JSON"""
        all_text = []
        for result in results:
            url = result.get("transcription_url", "")
            if not url:
                continue
            try:
                data = await asyncio.to_thread(lambda u=url: urlopen(u).read().decode("utf-8"))
                obj = json.loads(data)
                # DashScope 返回格式：{"transcripts": [{"text": "..."}]}
                for t in obj.get("transcripts", []):
                    text = t.get("text", "")
                    if text:
                        all_text.append(text)
            except Exception as e:
                logger.warning("下载转写结果失败: %s", e)

        full = "\n".join(all_text)
        logger.info("ASR 转写完成，共 %d 字", len(full))
        return full


# ─────────────────────────────────────────────
# 工厂函数
# ─────────────────────────────────────────────
def get_asr_service():
    logger.info("使用 DashScope ASR (model=%s, OSS bucket=%s)", settings.asr_model, settings.oss_bucket)
    return DashScopeAsrService()
