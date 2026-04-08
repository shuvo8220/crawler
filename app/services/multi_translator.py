"""
services/multi_translator.py  — EnterpriseCrawler v5.0
=======================================================
Translates any markdown/text content into any supported language.
System prompts are loaded from app/prompts/languages/<lang>.json.
Handles chunking for long articles automatically.
"""
from __future__ import annotations

from app.core.languages import lang_display
from app.core.logger import get_logger
from app.prompts.prompt_loader import get_translate_system
from app.services.groq_client import chat

log = get_logger("MultiTranslator")


def _build_system(lang_code: str) -> str:
    """Load the translation system prompt for the given language."""
    return get_translate_system(lang_code)


def _chunk_text(text: str, max_chars: int = 6000) -> list[str]:
    """Split large content at paragraph boundaries to stay within token limits."""
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    current = ""
    for para in text.split("\n\n"):
        if len(current) + len(para) + 2 > max_chars:
            if current:
                chunks.append(current.strip())
            current = para
        else:
            current = current + "\n\n" + para if current else para
    if current:
        chunks.append(current.strip())
    return chunks


async def translate_content(
    text: str,
    target_lang: str,
    title: str = "",
) -> str:
    """
    Translate markdown/text content to target_lang.
    Handles chunking for long articles automatically.
    Returns translated text.
    """
    system = _build_system(target_lang)
    chunks = _chunk_text(text)
    translated_parts: list[str] = []

    for i, chunk in enumerate(chunks):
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
            translated_parts.append(result.strip())
            log.info(
                f"Translated chunk {i+1}/{len(chunks)} → {lang_display(target_lang)}"
            )
        except Exception as exc:
            log.error(
                f"Translation failed chunk {i+1}/{len(chunks)} "
                f"[{target_lang}]: {exc}"
            )
            translated_parts.append(chunk)  # fallback: keep original chunk

    return "\n\n".join(translated_parts)
