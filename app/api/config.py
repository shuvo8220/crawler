"""
api/config.py
=============
POST /config/blog-settings          — set global blog/SEO settings
POST /config/blog-settings/{domain} — set domain-specific settings
GET  /config/blog-settings          — get current global settings
GET  /config/blog-settings/{domain} — get domain-specific settings
GET  /config/schema                 — return the full JSON schema for BlogSettings
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.blog_settings import (
    BlogSettings,
    load_blog_settings,
    save_blog_settings,
    load_global_settings,
    save_global_settings,
)
from app.core.config import settings as app_settings
from app.core.logger import get_logger

log = get_logger("API.Config")
router = APIRouter(prefix="/config", tags=["Config"])


# ── Response models ───────────────────────────────────────────────

class SettingsResponse(BaseModel):
    domain: str
    settings: dict
    message: str


# ── Endpoints ─────────────────────────────────────────────────────

@router.get("/schema", summary="Get the JSON schema for blog settings")
async def get_schema():
    """
    Returns the full JSON schema for `BlogSettings`.
    Use this to understand all configurable fields before calling
    `POST /config/blog-settings`.
    """
    return BlogSettings.model_json_schema()


@router.get("/blog-settings", response_model=SettingsResponse,
            summary="Get global blog/SEO settings")
async def get_global_settings():
    """Returns the current global default blog settings."""
    bs = load_global_settings()
    return SettingsResponse(
        domain="_global",
        settings=bs.model_dump(),
        message="Global settings loaded.",
    )


@router.post("/blog-settings", response_model=SettingsResponse,
             summary="Set global blog/SEO settings")
async def set_global_settings(bs: BlogSettings):
    """
    Update the global default blog/SEO settings.

    These settings are used as defaults for all crawl jobs unless
    overridden by domain-specific settings.

    **Key fields:**
    - `company_name`: your brand name
    - `niche`: product/service niche description
    - `target_market`: e.g. "Bangladesh", "Germany", "UAE"
    - `target_cities`: list of cities for local SEO
    - `currency`: e.g. "BDT", "EUR", "AED"
    - `translation_languages`: list of language codes to translate into
    - `sqa_rules`, `word_rules`, `industry_rules`: SEO prompt rules
    """
    save_global_settings(bs)
    log.info(f"Global blog settings updated: niche={bs.niche} market={bs.target_market}")
    return SettingsResponse(
        domain="_global",
        settings=bs.model_dump(),
        message="Global settings saved successfully.",
    )


@router.get("/blog-settings/{domain}", response_model=SettingsResponse,
            summary="Get blog settings for a specific domain")
async def get_domain_settings(domain: str):
    """Returns blog settings for a specific crawled domain."""
    import os
    domain_path = os.path.join(app_settings.CRAWL_DIR, domain)
    if not os.path.isdir(domain_path):
        raise HTTPException(
            status_code=404,
            detail=f"Domain '{domain}' not found. Run POST /scrape first.",
        )
    bs = load_blog_settings(domain)
    return SettingsResponse(
        domain=domain,
        settings=bs.model_dump(),
        message=f"Settings for domain '{domain}' loaded.",
    )


@router.post("/blog-settings/{domain}", response_model=SettingsResponse,
             summary="Set blog settings for a specific domain")
async def set_domain_settings(domain: str, bs: BlogSettings):
    """
    Set domain-specific blog/SEO settings.
    These override global settings for crawl jobs targeting this domain.
    """
    save_blog_settings(domain, bs)
    log.info(f"Domain settings updated: domain={domain} niche={bs.niche}")
    return SettingsResponse(
        domain=domain,
        settings=bs.model_dump(),
        message=f"Settings for domain '{domain}' saved successfully.",
    )
