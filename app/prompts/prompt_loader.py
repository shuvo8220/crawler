"""
prompts/prompt_loader.py
========================
Loads per-language prompt configs from app/prompts/languages/<lang>.json.
Falls back to English if a language file doesn't exist yet.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.core.logger import get_logger

log = get_logger("PromptLoader")

_LANG_DIR = Path(__file__).parent / "languages"


@lru_cache(maxsize=64)
def load_lang_prompts(lang_code: str) -> dict:
    """
    Load prompt config for a language code.
    Returns English defaults if the language file doesn't exist.
    """
    path = _LANG_DIR / f"{lang_code}.json"
    if not path.exists():
        log.warning(f"No prompt file for '{lang_code}' — falling back to 'en'")
        path = _LANG_DIR / "en.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        log.error(f"Failed to load prompt file {path}: {exc}")
        return {}


def get_translate_system(lang_code: str) -> str:
    """Get the system prompt for translation into lang_code."""
    data = load_lang_prompts(lang_code)
    return data.get("system_translate", "Translate the content accurately. Preserve Markdown.")


def get_summarize_system(lang_code: str) -> str:
    """Get the system prompt for summarization in lang_code."""
    data = load_lang_prompts(lang_code)
    return data.get(
        "system_summarize",
        "Summarize the content in no more than 600 words. Write in flowing paragraphs.",
    )


def get_seo_system(lang_code: str) -> str:
    """Get the system prompt for SEO prompt generation in lang_code."""
    data = load_lang_prompts(lang_code)
    return data.get("system_seo", "Generate SEO keywords and search queries.")


def is_rtl(lang_code: str) -> bool:
    """Returns True if the language is right-to-left."""
    return bool(load_lang_prompts(lang_code).get("rtl", False))


def list_available_langs() -> list[str]:
    """Returns all language codes that have a prompt file."""
    return [p.stem for p in sorted(_LANG_DIR.glob("*.json"))]
