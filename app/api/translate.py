"""
api/translate.py
================
POST /translate          — translate content (paste or URL)
GET  /translate/languages — list all supported languages
"""
from __future__ import annotations

import os
import time
import hashlib
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

import httpx
import trafilatura
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.core.config import settings
from app.core.languages import validate_lang, lang_display, SUPPORTED_LANGUAGES
from app.core.logger import get_logger
from app.services.multi_translator import translate_content, _chunk_text

log = get_logger("API.Translate")
router = APIRouter(prefix="/translate", tags=["Translate"])


# ── Schemas ───────────────────────────────────────────────────────

class TranslateRequest(BaseModel):
    content: str | None = Field(
        None,
        description="Paste raw markdown or plain text directly.",
    )
    url: str | None = Field(
        None,
        description=(
            "A live web URL (query params are stripped before fetching) "
            "or a local .md file path."
        ),
    )
    target_lang: str = Field(
        "ar",
        description=(
            "Target language code. "
            "High-traffic: en, ar, fr, de, es, pt, ru, bn, tr, fa. "
            "See GET /translate/languages for full list."
        ),
    )
    title: str = Field("", description="Optional title for context (improves translation quality).")

    @field_validator("target_lang")
    @classmethod
    def _lang(cls, v: str) -> str:
        return validate_lang(v)

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        if not self.content and not self.url:
            raise ValueError("Provide either 'content' (text/markdown) or 'url'.")


class ChunkResult(BaseModel):
    chunk_id: str
    index: int
    char_count: int
    translated: str


class TranslateResponse(BaseModel):
    title: str
    source: str                  # "pasted" | "url" | "file"
    source_url: str | None       # original URL if provided
    target_lang: str
    target_lang_display: str
    model: str
    translated: str              # full joined translation
    chunks: list[ChunkResult]    # per-chunk breakdown
    total_chunks: int
    char_count_original: int
    char_count_translated: int
    translated_at: str


# ── Helpers ───────────────────────────────────────────────────────

def _strip_query(url: str) -> str:
    """Remove query params and fragments — keeps scheme + netloc + path only."""
    p = urlparse(url)
    return urlunparse((p.scheme, p.netloc, p.path, "", "", ""))


def _chunk_id(index: int, text: str) -> str:
    raw = f"{index}:{text[:40]}"
    return hashlib.md5(raw.encode()).hexdigest()[:8]


async def _resolve_content(req: TranslateRequest) -> tuple[str, str, str | None]:
    """Returns (text, source_label, source_url)."""
    if req.content:
        return req.content, "pasted", None

    url = req.url  # type: ignore[assignment]

    # Local file path
    if not url.startswith(("http://", "https://")):
        if not os.path.exists(url):
            raise HTTPException(status_code=404, detail=f"File not found: {url}")
        with open(url, encoding="utf-8") as f:
            return f.read(), "file", url

    # Strip query params before fetching
    clean_url = _strip_query(url)
    if clean_url != url:
        log.info(f"Stripped query params: {url} → {clean_url}")

    try:
        async with httpx.AsyncClient(
            timeout=25,
            follow_redirects=True,
            headers={"User-Agent": settings.USER_AGENT},
        ) as client:
            r = await client.get(clean_url)
            r.raise_for_status()
        text = trafilatura.extract(
            r.text,
            include_tables=True,
            include_comments=False,
            favor_precision=True,
        ) or r.text[:8000]
        return text, "url", clean_url

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Failed to fetch URL — HTTP {exc.response.status_code}: {clean_url}. "
                f"Check the URL is publicly accessible."
            ),
        )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail=f"Request timed out fetching: {clean_url}",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch URL: {exc}",
        )


# ── Endpoint ──────────────────────────────────────────────────────

@router.post("", response_model=TranslateResponse,
             summary="Translate a blog post or any text/markdown")
async def translate_blog(req: TranslateRequest):
    """
    Translate content to any supported language.

    **Input — choose one:**
    - `content`: paste raw markdown or plain text
    - `url`: live web URL (query params stripped automatically) or local `.md` file path

    **Response includes:**
    - `translated`: full translated text
    - `chunks[]`: each chunk with its own `chunk_id`, index, and translated text
    - `char_count_original` / `char_count_translated`: size metrics
    - `model`: which LLM was used
    - `translated_at`: ISO timestamp

    Long articles are split at paragraph boundaries and translated in chunks.
    """
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail=(
                "GROQ_API_KEY is not configured. "
                "Set it in your .env file to enable translation."
            ),
        )

    text, source, source_url = await _resolve_content(req)

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="No content to translate — the input resolved to empty text.",
        )

    title = req.title or (
        urlparse(source_url).path.split("/")[-1].replace("-", " ").replace("_", " ")
        if source_url else ""
    )

    log.info(
        f"Translating [{source}] → {lang_display(req.target_lang)} "
        f"| chars={len(text)} | title={title[:60]!r}"
    )

    # Translate chunk by chunk, collect results
    raw_chunks = _chunk_text(text)
    chunk_results: list[ChunkResult] = []
    translated_parts: list[str] = []

    from app.services.multi_translator import _build_system
    from app.services.groq_client import chat

    system = _build_system(req.target_lang)

    for i, chunk in enumerate(raw_chunks):
        user_msg = chunk
        if i == 0 and title:
            user_msg = f"[Article: {title}]\n\n{chunk}"
        try:
            result = await chat(
                system=system,
                user=user_msg,
                max_tokens=3000,
                temperature=0.3,
                json_mode=False,
            )
            result = result.strip()
        except Exception as exc:
            log.error(f"Chunk {i+1}/{len(raw_chunks)} translation failed: {exc}")
            result = chunk  # fallback: keep original

        cid = _chunk_id(i, chunk)
        chunk_results.append(ChunkResult(
            chunk_id=cid,
            index=i,
            char_count=len(chunk),
            translated=result,
        ))
        translated_parts.append(result)
        log.info(
            f"Chunk {i+1}/{len(raw_chunks)} [{cid}] → "
            f"{lang_display(req.target_lang)} ({len(result)} chars)"
        )

    full_translation = "\n\n".join(translated_parts)

    return TranslateResponse(
        title=title,
        source=source,
        source_url=source_url,
        target_lang=req.target_lang,
        target_lang_display=lang_display(req.target_lang),
        model=settings.GROQ_MODEL,
        translated=full_translation,
        chunks=chunk_results,
        total_chunks=len(chunk_results),
        char_count_original=len(text),
        char_count_translated=len(full_translation),
        translated_at=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/languages", summary="List all supported translation languages")
async def list_languages():
    """Returns all supported language codes with display names and script type."""
    return {
        "total": len(SUPPORTED_LANGUAGES),
        "high_traffic": ["en", "ar", "fr", "de", "es", "pt", "ru", "bn", "tr", "fa"],
        "supported_languages": [
            {
                "code":   code,
                "name":   name,
                "native": native,
                "script": script,
            }
            for code, (name, native, script) in SUPPORTED_LANGUAGES.items()
        ],
    }
