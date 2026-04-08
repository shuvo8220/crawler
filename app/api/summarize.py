"""
api/summarize.py
================
POST /summarize
Summarize an existing blog post — paste markdown/text or provide a URL.
"""
from __future__ import annotations

import os
from urllib.parse import urlparse

import httpx
import trafilatura
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from app.core.config import settings
from app.core.logger import get_logger
from app.services.summarizer import GroqSummarizer

log = get_logger("API.Summarize")
router = APIRouter(prefix="/summarize", tags=["Summarize"])

_summarizer = GroqSummarizer()


# ── Schemas ───────────────────────────────────────────────────────

class SummarizeRequest(BaseModel):
    """
    Provide EITHER `content` (paste markdown/text)
    OR `url` (live web URL or local .md file path).
    """
    content: str | None = None
    url: str | None = None
    title: str = ""
    max_words: int = 600

    @field_validator("max_words")
    @classmethod
    def _words(cls, v: int) -> int:
        if not (50 <= v <= 1500):
            raise ValueError("max_words must be between 50 and 1500")
        return v

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        if not self.content and not self.url:
            raise ValueError("Provide either 'content' (text/markdown) or 'url'")


class SummarizeResponse(BaseModel):
    title: str
    source: str
    summary: str
    char_count_original: int
    word_count_summary: int


# ── Helpers ───────────────────────────────────────────────────────

async def _resolve_content(req: SummarizeRequest) -> tuple[str, str, str]:
    """Returns (text, source_label, title)."""
    if req.content:
        return req.content, "pasted", req.title

    url = req.url  # type: ignore[assignment]

    # Local file
    if not url.startswith(("http://", "https://")):
        if not os.path.exists(url):
            raise HTTPException(status_code=404, detail=f"File not found: {url}")
        with open(url, encoding="utf-8") as f:
            text = f.read()
        title = req.title or os.path.basename(url).replace(".md", "").replace("_", " ")
        return text, "file", title

    # Live URL
    try:
        async with httpx.AsyncClient(
            timeout=20, follow_redirects=True,
            headers={"User-Agent": settings.USER_AGENT},
        ) as client:
            r = await client.get(url)
            r.raise_for_status()
        text  = trafilatura.extract(r.text, include_tables=True) or r.text[:8000]
        title = req.title or urlparse(url).path.split("/")[-1]
        return text, "url", title
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch URL (HTTP {exc.response.status_code}): {url}",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch URL: {exc}")


# ── Endpoint ──────────────────────────────────────────────────────

@router.post("", response_model=SummarizeResponse,
             summary="Summarize a blog post or any text/markdown")
async def summarize_blog(req: SummarizeRequest):
    """
    Generate a clean AI summary of any content.

    **Input options:**
    - `content`: paste raw markdown or plain text
    - `url`: a live web URL or a local `.md` file path

    The summary is written in flowing paragraphs (no bullet points),
    preserving all key facts, names, numbers, and certifications.
    """
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured. Summarization unavailable.",
        )

    text, source, title = await _resolve_content(req)

    if not text.strip():
        raise HTTPException(status_code=422, detail="No content to summarize — input is empty.")

    log.info(f"Summarizing [{source}] | chars={len(text)} | title={title[:60]}")

    summary = await _summarizer.summarize(title, text)
    word_count = len(summary.split())

    return SummarizeResponse(
        title=title,
        source=source,
        summary=summary,
        char_count_original=len(text),
        word_count_summary=word_count,
    )
