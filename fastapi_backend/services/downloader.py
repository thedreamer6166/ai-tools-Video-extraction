"""
yt-dlp 音频提取服务
支持 Linux 环境的稳定音频抽取，包含超时、URL 非法等完整异常处理
"""

import os
import re
import asyncio
import logging
import subprocess
from pathlib import Path
from typing import Optional, Callable

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# ─────────────────────────────────────────────
# 自定义异常体系
# ─────────────────────────────────────────────
class YtDlpError(Exception):
    """yt-dlp 通用错误基类"""


class InvalidUrlError(YtDlpError):
    """URL 格式非法或平台不支持"""


class DownloadTimeoutError(YtDlpError):
    """下载超时"""


class DownloadFailedError(YtDlpError):
    """下载失败（网络、版权等原因）"""


# ─────────────────────────────────────────────
# URL 预验证
# ─────────────────────────────────────────────
_URL_PATTERN = re.compile(
    r"^https?://"                         # schema
    r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
    r"localhost|"
    r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
    r"(?::\d+)?"
    r"(?:/?|[/?]\S+)$",
    re.IGNORECASE,
)


def validate_url(url: str) -> None:
    """
    快速校验 URL 合法性，不走网络请求。
    非法时抛出 InvalidUrlError。
    """
    url = url.strip()
    if not url:
        raise InvalidUrlError("URL 不能为空")
    if not _URL_PATTERN.match(url):
        raise InvalidUrlError(f"非法 URL 格式: {url!r}")


# ─────────────────────────────────────────────
# yt-dlp 命令构建
# ─────────────────────────────────────────────
def _build_ytdlp_cmd(url: str, output_path: str) -> list[str]:
    """
    构建 yt-dlp 命令行参数列表。
    - 统一提取为 m4a/mp3（opus 备选），方便 ASR 处理
    - 限制单文件最大时长 3 小时，防止意外拉取超长内容
    """
    cmd = [
        settings.ytdlp_path,                 # 使用配置的绝对路径
        "--ffmpeg-location", settings.ffmpeg_path,
        "--no-playlist",                     # 仅处理单个视频，不展开播放列表
        "--extract-audio",                   # 提取纯音频
        "--audio-format", "mp3",             # 统一输出 mp3（ASR 兼容性最佳）
        "--audio-quality", "5",              # 适中音质（0=最高, 10=最低）
        "--match-filter", "duration < 10800",  # 过滤超过 3 小时的视频
        "--output", output_path,
        "--no-warnings",
        "--quiet",
        "--progress",
    ]

    # 代理配置
    if settings.ytdlp_proxy:
        cmd.extend(["--proxy", settings.ytdlp_proxy])

    cmd.append(url)
    return cmd


# ─────────────────────────────────────────────
# 核心异步下载函数
# ─────────────────────────────────────────────
async def extract_audio(
    url: str,
    task_id: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> str:
    """
    异步调用 yt-dlp 提取音频文件。

    Args:
        url:               视频 URL
        task_id:           任务 ID（用于隔离输出文件）
        progress_callback: 可选的进度回调 callback(percent: int, msg: str)

    Returns:
        提取后的本地音频文件完整路径

    Raises:
        InvalidUrlError:     URL 非法
        DownloadTimeoutError: 超时
        DownloadFailedError:  其他下载失败
    """
    # 1. URL 预校验
    validate_url(url)

    # 2. 准备输出路径
    output_dir = Path(settings.audio_output_dir) / task_id
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(output_dir / "audio.%(ext)s")

    # 3. 构建命令
    cmd = _build_ytdlp_cmd(url, output_template)
    logger.info("[%s] 执行命令: %s", task_id, " ".join(cmd))

    if progress_callback:
        progress_callback(5, "开始下载音频...")

    # 4. 执行下载 (使用 to_thread + subprocess.run 以确保 Windows 兼容性)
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
        stdout, stderr = result.stdout, result.stderr
        returncode = result.returncode
        
    except subprocess.TimeoutExpired:
        logger.error("[%s] yt-dlp 下载超时 (%ss)", task_id, settings.ytdlp_timeout)
        raise DownloadTimeoutError(
            f"下载超时（超过 {settings.ytdlp_timeout} 秒），"
            "请检查网络或代理配置"
        )
    except Exception as e:
        logger.exception("[%s] 执行 yt-dlp 时发生未知错误", task_id)
        raise DownloadFailedError(f"执行失败: {e}")

    # 5. 检查退出码
    if returncode != 0:
        err_msg = stderr.strip()
        logger.error("[%s] yt-dlp 失败 (code=%d): %s", task_id, returncode, err_msg)

        # 识别常见错误类型并给出友好提示
        if "is not a valid URL" in err_msg or "Unsupported URL" in err_msg:
            raise InvalidUrlError(f"URL 不支持或无法解析: {url}")
        if "Private video" in err_msg or "members-only" in err_msg:
            raise DownloadFailedError("视频为私有或付费内容，无法下载")
        if "Video unavailable" in err_msg:
            raise DownloadFailedError("视频不可用（已删除或地区限制）")
        raise DownloadFailedError(f"下载失败: {err_msg[:300]}")

    # 6. 定位输出文件
    audio_file = _find_output_file(output_dir)
    if not audio_file:
        raise DownloadFailedError("下载虽完成，但未找到音频输出文件")

    file_size_mb = audio_file.stat().st_size / 1_048_576
    logger.info("[%s] 音频提取成功: %s (%.1f MB)", task_id, audio_file, file_size_mb)

    if progress_callback:
        progress_callback(30, f"音频下载完成（{file_size_mb:.1f} MB）")

    return str(audio_file)


def _find_output_file(output_dir: Path) -> Optional[Path]:
    """在输出目录中寻找第一个音频文件"""
    audio_exts = {".mp3", ".m4a", ".opus", ".webm", ".ogg", ".wav", ".flac"}
    for f in output_dir.iterdir():
        if f.suffix.lower() in audio_exts:
            return f
    return None


# ─────────────────────────────────────────────
# 清理临时音频文件
# ─────────────────────────────────────────────
def cleanup_task_files(task_id: str) -> None:
    """清理指定任务产生的临时音频文件"""
    import shutil
    task_dir = Path(settings.audio_output_dir) / task_id
    if task_dir.exists():
        shutil.rmtree(task_dir, ignore_errors=True)
        logger.info("[%s] 临时音频文件已清理", task_id)
