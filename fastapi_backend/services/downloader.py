"""
yt-dlp audio extraction service.
"""

import asyncio
import logging
import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class YtDlpError(Exception):
    """Base yt-dlp error."""


class InvalidUrlError(YtDlpError):
    """Raised when the input URL is invalid."""


class DownloadTimeoutError(YtDlpError):
    """Raised when downloading exceeds the configured timeout."""


class DownloadFailedError(YtDlpError):
    """Raised when yt-dlp returns an error."""


_URL_PATTERN = re.compile(
    r"^https?://"
    r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
    r"localhost|"
    r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
    r"(?::\d+)?"
    r"(?:/?|[/?]\S+)$",
    re.IGNORECASE,
)


def validate_url(url: str) -> None:
    url = url.strip()
    if not url:
      raise InvalidUrlError("URL 不能为空")
    if not _URL_PATTERN.match(url):
      raise InvalidUrlError(f"无效的视频链接: {url!r}")


def _clean_setting(value: Optional[str]) -> str:
    return (value or "").strip()


def _should_pass_ffmpeg_location(ffmpeg_path: str) -> bool:
    """
    Only pass --ffmpeg-location when the setting is a real path.
    Plain command names like "ffmpeg" work better through PATH.
    """
    if not ffmpeg_path:
        return False
    return "/" in ffmpeg_path or "\\" in ffmpeg_path or ffmpeg_path.endswith(".exe")


def _build_ytdlp_cmd(url: str, output_path: str) -> list[str]:
    ytdlp_path = _clean_setting(settings.ytdlp_path) or "yt-dlp"
    ffmpeg_path = _clean_setting(settings.ffmpeg_path)
    proxy = _clean_setting(settings.ytdlp_proxy)

    cmd = [
        ytdlp_path,
        "--no-playlist",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "5",
        "--match-filter", "duration < 10800",
        "--output", output_path,
        "--no-warnings",
        "--quiet",
        "--progress",
        "--newline",
    ]

    if _should_pass_ffmpeg_location(ffmpeg_path):
        cmd.extend(["--ffmpeg-location", ffmpeg_path])

    if proxy:
        cmd.extend(["--proxy", proxy])

    cmd.append(url)
    return cmd


async def extract_audio(
    url: str,
    task_id: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> str:
    validate_url(url)

    output_dir = Path(settings.audio_output_dir) / task_id
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(output_dir / "audio.%(ext)s")

    cmd = _build_ytdlp_cmd(url, output_template)
    logger.info("[%s] 执行命令: %s", task_id, " ".join(cmd))

    if progress_callback:
        progress_callback(5, "正在准备下载音频...")

    try:
        def run_ytdlp():
            return subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=settings.ytdlp_timeout,
            )

        result = await asyncio.to_thread(run_ytdlp)
        stderr = result.stderr or ""
        returncode = result.returncode

    except subprocess.TimeoutExpired:
        logger.error("[%s] yt-dlp 下载超时 (%ss)", task_id, settings.ytdlp_timeout)
        raise DownloadTimeoutError(
            f"下载超时，已超过 {settings.ytdlp_timeout} 秒，请稍后重试"
        )
    except FileNotFoundError as e:
        logger.exception("[%s] yt-dlp 或 ffmpeg 未安装: %s", task_id, e)
        raise DownloadFailedError("下载环境不完整：yt-dlp 或 ffmpeg 不可用")
    except Exception as e:
        logger.exception("[%s] 执行 yt-dlp 时发生异常", task_id)
        raise DownloadFailedError(f"执行下载器失败: {e}")

    if returncode != 0:
        err_msg = stderr.strip() or "未知错误"
        logger.error("[%s] yt-dlp 失败 (code=%d): %s", task_id, returncode, err_msg)

        lower_msg = err_msg.lower()
        if "is not a valid url" in lower_msg or "unsupported url" in lower_msg:
            raise InvalidUrlError(f"视频链接无效或暂不支持: {url}")
        if "private video" in lower_msg or "members-only" in lower_msg:
            raise DownloadFailedError("该视频需要登录或无访问权限，暂时无法下载")
        if "video unavailable" in lower_msg:
            raise DownloadFailedError("视频不可用，可能已下架或存在区域限制")
        if "noneType".lower() in lower_msg:
            raise DownloadFailedError(
                "下载器参数解析失败，通常是 ffmpeg/yt-dlp 路径配置不兼容导致的"
            )

        raise DownloadFailedError(f"下载音频失败: {err_msg[:300]}")

    audio_file = _find_output_file(output_dir)
    if not audio_file:
        raise DownloadFailedError("下载完成但没有找到导出的音频文件")

    file_size_mb = audio_file.stat().st_size / 1_048_576
    logger.info("[%s] 音频提取成功: %s (%.1f MB)", task_id, audio_file, file_size_mb)

    if progress_callback:
        progress_callback(30, f"音频下载完成，大小约 {file_size_mb:.1f} MB")

    return str(audio_file)


def _find_output_file(output_dir: Path) -> Optional[Path]:
    audio_exts = {".mp3", ".m4a", ".opus", ".webm", ".ogg", ".wav", ".flac"}
    for file in output_dir.iterdir():
        if file.suffix.lower() in audio_exts:
            return file
    return None


def cleanup_task_files(task_id: str) -> None:
    task_dir = Path(settings.audio_output_dir) / task_id
    if task_dir.exists():
        shutil.rmtree(task_dir, ignore_errors=True)
        logger.info("[%s] 临时音频目录已清理", task_id)
