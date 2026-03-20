"""
任务编排器 (Task Orchestrator) - WebSocket 兼容版
将 下载 → ASR → LLM 三步异步串联，通过异步 update_fn 推送进度。
"""

import asyncio
import logging
import sys
import traceback
from pathlib import Path
from typing import Awaitable, Callable, Optional

from services import (
    extract_audio,
    cleanup_task_files,
    InvalidUrlError,
    DownloadTimeoutError,
    DownloadFailedError,
    get_asr_service,
    AsrError,
    LLMSummaryService,
)

logger = logging.getLogger(__name__)

# update_fn 签名：async (task_id, status, progress, message) -> None
UpdateFn = Callable[[str, str, int, str], Awaitable[None]]


async def run_extraction_pipeline(
    task_id: str,
    url: str,
    language: str,
    summary_language: str,
    update_fn: UpdateFn,
) -> None:
    """
    完整的视频提取流水线（异步）：
    1. yt-dlp 提取音频
    2. ASR 语音转文字
    3. LLM 生成摘要
    """
    try:
        audio_path: Optional[str] = None

        async def progress(percent: int, msg: str, status: str = "processing"):
            await update_fn(task_id, status, percent, msg)
            sys.stdout.flush()

        try:
            # ── 步骤 1：下载音频 ──────────────────────────────────
            await update_fn(task_id, "downloading", 5, "正在下载视频音频...")
            try:
                audio_path = await extract_audio(
                    url=url,
                    task_id=task_id,
                    progress_callback=lambda p, m: asyncio.create_task(
                        progress(p, m, "downloading")
                    ),
                )
            except InvalidUrlError as e:
                await update_fn(task_id, "error", 0, str(e))
                return
            except DownloadTimeoutError as e:
                await update_fn(task_id, "error", 0, str(e))
                return
            except DownloadFailedError as e:
                await update_fn(task_id, "error", 0, str(e))
                return

            # ── 步骤 2：ASR 语音转文字 ────────────────────────────
            await update_fn(task_id, "transcribing", 35, "正在进行语音识别...")
            asr_service = get_asr_service()

            try:
                transcript = await asr_service.transcribe(
                    audio_file_path=audio_path,
                    language=language,
                    progress_callback=lambda p, m: asyncio.create_task(
                        progress(p, m, "transcribing")
                    ),
                )
            except AsrError as e:
                await update_fn(task_id, "error", 0, f"语音识别失败: {e}")
                return

            # ── 步骤 3：LLM 生成摘要 ──────────────────────────────
            await update_fn(task_id, "summarizing", 68, "AI 正在生成内容摘要...")
            llm_service = LLMSummaryService()
            try:
                result = await llm_service.summarize(
                    transcript=transcript,
                    language=summary_language,
                    progress_callback=lambda p, m: asyncio.create_task(
                        progress(p, m, "summarizing")
                    ),
                )
            except Exception as e:
                await update_fn(task_id, "error", 0, f"AI 摘要生成失败: {e}")
                return

            # ── 完成 ─────────────────────────────────────────────
            try:
                _save_to_disk(task_id, transcript, result["summary"], result["model_used"])
                _store_results(task_id, transcript, result["summary"], result["model_used"])
            except Exception as e:
                logger.error("[%s] 结果保存失败: %s", task_id, e)

            logger.info("[%s] 流水线执行成功", task_id)
            await update_fn(
                task_id, "done", 100,
                f"处理完成！使用模型: {result['model_used']}"
                + ("（已降级）" if result.get("used_fallback") else ""),
            )

        except Exception as e:
            logger.exception("[%s] 流水线主循环捕获异常", task_id)
            await update_fn(task_id, "error", 0, f"主循环错误: {type(e).__name__}: {e}")

        finally:
            if audio_path:
                try:
                    cleanup_task_files(task_id)
                except Exception:
                    pass
    except Exception as e:
        with open("CRITICAL_FATAL.txt", "a", encoding="utf-8") as f:
            f.write(f"CRITICAL FATAL: {traceback.format_exc()}\n")
        print(f"CRITICAL FATAL: {e}", file=sys.stderr)


def _save_to_disk(task_id: str, transcript: str, summary: str, model: str):
    """持久化保存到 results 目录"""
    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    
    file_path = out_dir / f"{task_id}.md"
    content = f"# Task ID: {task_id}\nModel: {model}\n\n## Summary\n\n{summary}\n\n## Transcript\n\n{transcript}\n"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    logger.info("[%s] 结果已保存至: %s", task_id, file_path)


# ─────────────────────────────────────────────
# 结果存储（内存，生产可替换 Redis / DB）
# ─────────────────────────────────────────────
_results_store: dict[str, dict] = {}


def _store_results(task_id: str, transcript: str, summary: str, model: str):
    _results_store[task_id] = {
        "transcript": transcript,
        "summary": summary,
        "model_used": model,
    }


def get_task_results(task_id: str) -> Optional[dict]:
    return _results_store.get(task_id)
