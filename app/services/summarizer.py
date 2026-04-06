"""
services/summarizer.py  — EnterpriseCrawler v5.0
=================================================
ISummarizer → GroqSummarizer

Summarizes any crawled text into ≤500 words.
Works for any site/niche — blog posts, product pages, articles.
Uses same Groq model as rest of the pipeline.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.logger import get_logger
from app.services.groq_client import chat

log = get_logger("Summarizer")

# ~150 tokens
_SYSTEM = """\
You are an expert content summarizer. Summarize the given text into a clean, \
well-structured English summary of no more than 500 words.

Rules:
- Write in clear, flowing paragraphs (no bullet points)
- Preserve all key facts, main arguments, and important details
- Keep the original tone (informative, marketing, educational, etc.)
- Start directly with the content — no preamble like "Here is a summary"
- End with the most important takeaway or conclusion
- Maximum 500 words — be concise but complete"""


def _trim_input(text: str, max_chars: int = 4000) -> str:
    """~1000 tokens of input — enough for accurate summarization."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    last_para = cut.rfind("\n\n")
    return cut[:last_para] if last_para > 1000 else cut


class ISummarizer(ABC):
    @abstractmethod
    async def summarize(self, title: str, text: str) -> str: ...


class GroqSummarizer(ISummarizer):
    async def summarize(self, title: str, text: str) -> str:
        user_msg = f"TITLE: {title}\n\nCONTENT:\n{_trim_input(text)}"
        try:
            summary = await chat(
                system=_SYSTEM,
                user=user_msg,
                max_tokens=900,   # ~500 words fits in ~700 tokens, 900 is safe
                temperature=0.3,
                json_mode=False,
            )
            log.info(f"Summarized: {title[:60]}")
            return summary.strip()
        except Exception as exc:
            log.error(f"Summarizer failed [{title[:60]}]: {exc}")
            return text[:2000]  # fallback: return truncated original
