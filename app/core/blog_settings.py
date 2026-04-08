"""
core/blog_settings.py
=====================
User-configurable blog/SEO settings schema.
Stored per-domain in crawled_data/<domain>/settings.json
and also patchable at runtime via POST /config/blog-settings.
"""
from __future__ import annotations

import json
import os
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import settings


class SQARules(BaseModel):
    query_mix: str = "1 informational + 1 navigational + 3 transactional"
    must_include: list[str] = Field(default_factory=list)
    language: str = "Natural language matching the target market"


class WordRules(BaseModel):
    phrase_length: str = "3-5 words"
    keyword_mix: str = "1 primary + 2 secondary + 2 LSI/semantic"
    trust_signals: list[str] = Field(default_factory=lambda: ["certified", "authentic", "pure"])
    bd_angle: list[str] = Field(default_factory=list)
    language: str = "Clean language directly usable in SEO tools"


class IndustryRules(BaseModel):
    tone: str = "Formal, analytical, evaluation-oriented"
    cover_topics: list[str] = Field(default_factory=list)
    language: str = "Professional register"


class BlogSettings(BaseModel):
    """
    Full user-configurable blog settings.
    All fields have sensible defaults — only override what you need.
    """
    company_name: str = ""
    niche: str = "general"
    target_market: str = "Global"
    target_cities: list[str] = Field(default_factory=list)
    currency: str = "USD"
    origin: str = ""
    do_not_translate: list[str] = Field(
        default_factory=lambda: ["BSTI", "FSSAI", "NPOP", "PGS-India"]
    )
    default_language: str = "en"
    translation_languages: list[str] = Field(
        default_factory=lambda: ["bn"],
        description="Languages to translate blog posts into by default",
    )
    sqa_rules: SQARules = Field(default_factory=SQARules)
    word_rules: WordRules = Field(default_factory=WordRules)
    industry_rules: IndustryRules = Field(default_factory=IndustryRules)

    # Extra free-form context injected into prompts
    extra_prompt_context: str = ""


# ── Persistence helpers ───────────────────────────────────────────

def _settings_path(domain: str) -> str:
    safe = domain.replace(".", "_").replace("/", "_")
    base = os.path.join(settings.CRAWL_DIR, safe)
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "blog_settings.json")


def load_blog_settings(domain: str) -> BlogSettings:
    """Load domain-specific settings, falling back to defaults."""
    path = _settings_path(domain)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return BlogSettings(**data)
        except Exception:
            pass
    return BlogSettings()


def save_blog_settings(domain: str, bs: BlogSettings) -> None:
    path = _settings_path(domain)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(bs.model_dump(), f, ensure_ascii=False, indent=2)


def load_global_settings() -> BlogSettings:
    """Load the global default settings (domain='_global')."""
    return load_blog_settings("_global")


def save_global_settings(bs: BlogSettings) -> None:
    save_blog_settings("_global", bs)


def blog_settings_to_seo_rules(bs: BlogSettings) -> dict[str, Any]:
    """Convert BlogSettings → seo_rules dict compatible with PromptEngine."""
    return {
        "company_name":     bs.company_name,
        "niche":            bs.niche,
        "target_market":    bs.target_market,
        "target_cities":    bs.target_cities,
        "currency":         bs.currency,
        "origin":           bs.origin,
        "do_not_translate": bs.do_not_translate,
        "sqa_rules": {
            "query_mix":    bs.sqa_rules.query_mix,
            "must_include": bs.sqa_rules.must_include,
            "language":     bs.sqa_rules.language,
        },
        "word_rules": {
            "trust_signals": bs.word_rules.trust_signals,
            "bd_angle":      bs.word_rules.bd_angle,
            "language":      bs.word_rules.language,
        },
        "industry_rules": {
            "cover_topics": bs.industry_rules.cover_topics,
            "language":     bs.industry_rules.language,
        },
    }
