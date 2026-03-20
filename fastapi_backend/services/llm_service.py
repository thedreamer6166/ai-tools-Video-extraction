"""
LLM 总结服务类
主力模型: qwen-max-latest
降级模型: qwen3-235b-a22b
使用 OpenAI SDK（通义千问兼容模式）
"""

import logging
from typing import Callable, Optional

from openai import AsyncOpenAI, APIStatusError, APIConnectionError, APITimeoutError

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# ─────────────────────────────────────────────
# 提示词模板
# ─────────────────────────────────────────────
SUMMARIZE_SYSTEM_PROMPT = """你是一位专业的内容分析师，擅长从音视频转录文本中提炼核心信息。
请按照以下结构对输入的转录文本进行分析和总结：

## 核心要点
- 列出 3-5 个最重要的核心观点或信息（每条一行）

## 内容摘要
用 2-3 段话，流畅地概括视频的主要内容、主题和结论。

## 关键词
列出 5-8 个能概括内容主题的关键词，用逗号分隔。

## 补充说明（可选）
如有独特见解、重要数据或值得关注的细节，在此补充。

---
请使用用户要求的语言输出，保持专业、客观、简洁的风格。"""


SUMMARIZE_USER_TEMPLATE = """请对以下视频转录文本进行总结分析：

<transcript>
{transcript}
</transcript>

请用{language}输出总结结果。"""

# 超长文本的截断字符限制（避免超出上下文窗口）
MAX_TRANSCRIPT_CHARS = 80_000


# ─────────────────────────────────────────────
# LLM 总结服务
# ─────────────────────────────────────────────
class LLMSummaryService:
    """
    使用通义千问（OpenAI 兼容模式）生成视频内容摘要。
    
    策略：
    1. 优先使用 qwen-max-latest
    2. 遇到 API 错误、限流、超时时，自动降级到 qwen3-235b-a22b
    3. 降级也失败时，抛出最终异常
    """

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=120.0,
        )
        self.primary_model = settings.llm_primary_model
        self.fallback_model = settings.llm_fallback_model

    async def summarize(
        self,
        transcript: str,
        language: str = "中文",
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> dict:
        """
        对转录文本生成 AI 摘要。

        Args:
            transcript:        语音识别的原始文本
            language:          摘要输出语言（如"中文"、"英文"）
            progress_callback: 进度回调 callback(percent: int, msg: str)

        Returns:
            {
                "summary": str,         # 格式化摘要 Markdown
                "model_used": str,      # 实际使用的模型名称
                "used_fallback": bool,  # 是否使用了降级模型
            }
        """
        if progress_callback:
            progress_callback(70, f"正在用 {self.primary_model} 生成 AI 摘要...")

        # 截断超长文本，保留首尾各 50% 的内容
        transcript = self._truncate_transcript(transcript)

        # 首先尝试主力模型
        try:
            summary = await self._call_llm(self.primary_model, transcript, language)
            logger.info("✅ 摘要生成成功（主力模型: %s）", self.primary_model)
            if progress_callback:
                progress_callback(95, "AI 摘要生成完成")
            return {
                "summary": summary,
                "model_used": self.primary_model,
                "used_fallback": False,
            }

        except (APIStatusError, APIConnectionError, APITimeoutError) as e:
            logger.warning(
                "⚠️  主力模型 %s 调用失败（%s），尝试降级到 %s...",
                self.primary_model, type(e).__name__, self.fallback_model,
            )
            if progress_callback:
                progress_callback(75, f"主力模型不可用，切换到降级模型 {self.fallback_model}...")

        # 降级模型重试
        try:
            summary = await self._call_llm(self.fallback_model, transcript, language)
            logger.info("✅ 摘要生成成功（降级模型: %s）", self.fallback_model)
            if progress_callback:
                progress_callback(95, "AI 摘要生成完成（降级模型）")
            return {
                "summary": summary,
                "model_used": self.fallback_model,
                "used_fallback": True,
            }

        except (APIStatusError, APIConnectionError, APITimeoutError) as e:
            logger.error("❌ 降级模型 %s 也调用失败: %s", self.fallback_model, e)
            raise RuntimeError(
                f"LLM 服务不可用：主力模型和降级模型均失败。最后错误: {e}"
            ) from e

    async def _call_llm(
        self,
        model: str,
        transcript: str,
        language: str,
    ) -> str:
        """调用指定 LLM 模型，返回摘要文本"""
        user_content = SUMMARIZE_USER_TEMPLATE.format(
            transcript=transcript,
            language=language,
        )

        response = await self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SUMMARIZE_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.3,      # 低随机性，确保摘要稳定可靠
            max_tokens=2048,
            stream=False,
        )

        content = response.choices[0].message.content
        if not content:
            raise RuntimeError(f"模型 {model} 返回了空内容")
        return content.strip()

    @staticmethod
    def _truncate_transcript(text: str) -> str:
        """
        当转录文本超过 MAX_TRANSCRIPT_CHARS 时，截取首尾各半，
        确保不丢失开头和结尾的关键内容。
        """
        if len(text) <= MAX_TRANSCRIPT_CHARS:
            return text

        half = MAX_TRANSCRIPT_CHARS // 2
        truncated = (
            text[:half]
            + "\n\n[... 内容过长，中间部分已省略 ...]\n\n"
            + text[-half:]
        )
        logger.warning(
            "转录文本过长（%d chars），已截断到 %d chars",
            len(text), len(truncated),
        )
        return truncated
