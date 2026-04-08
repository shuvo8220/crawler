"""
api/scrape.py
=============
POST /scrape          — start a crawl job
GET  /scrape/jobs     — list all jobs with full metadata
GET  /scrape/jobs/{id} — get a specific job
"""
from __future__ import annotations

import time
import hashlib
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx
import trafilatura
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.core.config import settings
from app.core.interfaces import SiteProfile
from app.core.logger import get_logger
from app.core.languages import validate_lang, SUPPORTED_LANGUAGES
from app.crawler_engine import CrawlerEngine
from app.services.browser_mgr import BrowserManager
from app.services.extractors import TrafilaturaExtractor, PlaywrightImageExtractor
from app.services.storage import LocalStorageManager
from app.services.site_profiler import OpenAISiteProfiler
from app.services.blog_parser import PlaywrightBlogParser, PlaywrightBlogFetcher
from app.services.blog_translator import GroqBlogLocalizer
from app.services.summarizer import GroqSummarizer
from app.services.strategies import (
    TextOnlyStrategy, ImageOnlyStrategy, HybridStrategy, BlogOnlyStrategy,
)
from app.prompts.prompt_engine import GroqPromptEngine

log = get_logger("API.Scrape")
router = APIRouter(prefix="/scrape", tags=["Scrape"])

# High-traffic language defaults (most requested globally)
_DEFAULT_LANG = "en"
_HIGH_TRAFFIC_LANGS = ["en", "ar", "fr", "de", "es", "pt", "ru", "bn", "tr", "fa"]


# ── Schemas ───────────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    url: str = Field(..., description="Target URL to crawl")
    max_pages: int = Field(20, ge=1, le=500, description="Max pages to crawl (1-500)")
    mode: str = Field(
        "hybrid",
        description="Crawl mode: text | image | hybrid | blog",
    )
    translate: bool = Field(False, description="Translate extracted content (blog mode)")
    translate_lang: str = Field(
        "ar",
        description=(
            f"Target language code. High-traffic defaults: {', '.join(_HIGH_TRAFFIC_LANGS)}. "
            "See GET /translate/languages for full list."
        ),
    )
    use_fast_model: bool = Field(
        False,
        description="Use faster/smaller model (GROQ_MODEL_BN). Default uses GROQ_MODEL.",
    )
    # OAuth placeholder — enforced when auth middleware is enabled
    authorize: str | None = Field(
        None,
        description="Bearer token (required when auth is enabled). Leave null for now.",
    )

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        return v.rstrip("/")

    @field_validator("mode")
    @classmethod
    def _mode(cls, v: str) -> str:
        valid = {"text", "image", "hybrid", "blog"}
        if v not in valid:
            raise ValueError(f"mode must be one of {sorted(valid)}")
        return v

    @field_validator("translate_lang")
    @classmethod
    def _lang(cls, v: str) -> str:
        return validate_lang(v)


class ScrapeResponse(BaseModel):
    message: str
    job_id: str
    url: str
    mode: str
    translate: bool
    translate_lang: str
    model: str
    docs: str = "/scrape/jobs/{job_id}"


# ── Job store ─────────────────────────────────────────────────────

class JobRecord:
    __slots__ = (
        "job_id", "url", "domain", "mode", "translate", "translate_lang",
        "model", "status", "error", "pages_crawled",
        "started_at", "finished_at", "duration_s",
    )

    def __init__(self, job_id: str, req: ScrapeRequest, model: str) -> None:
        self.job_id         = job_id
        self.url            = req.url
        self.domain         = urlparse(req.url).netloc
        self.mode           = req.mode
        self.translate      = req.translate
        self.translate_lang = req.translate_lang
        self.model          = model
        self.status         = "queued"
        self.error: str | None = None
        self.pages_crawled  = 0
        self.started_at     = datetime.now(timezone.utc).isoformat()
        self.finished_at: str | None = None
        self.duration_s: float | None = None

    def to_dict(self) -> dict:
        lang_entry = SUPPORTED_LANGUAGES.get(self.translate_lang, ("?", "?", "?"))
        return {
            "job_id":         self.job_id,
            "status":         self.status,
            "url":            self.url,
            "domain":         self.domain,
            "mode":           self.mode,
            "translate":      self.translate,
            "translate_lang": self.translate_lang,
            "translate_lang_display": f"{lang_entry[0]} ({lang_entry[1]})",
            "model":          self.model,
            "pages_crawled":  self.pages_crawled,
            "started_at":     self.started_at,
            "finished_at":    self.finished_at,
            "duration_s":     self.duration_s,
            "error":          self.error,
        }


_jobs: dict[str, JobRecord] = {}


def _make_job_id(url: str, mode: str) -> str:
    raw = f"{url}:{mode}:{time.time()}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


# ── Site profiler ─────────────────────────────────────────────────

async def _detect_profile(url: str, domain: str) -> SiteProfile:
    fallback = SiteProfile(
        domain=domain, site_type="blog", niche="general",
        locale="us", language="en", extra_context="",
    )
    if not settings.GROQ_API_KEY:
        return fallback
    try:
        async with httpx.AsyncClient(
            timeout=12, follow_redirects=True,
            headers={"User-Agent": settings.USER_AGENT},
        ) as client:
            r = await client.get(url)
        text = trafilatura.extract(r.text) or r.text[:2500]
        return await OpenAISiteProfiler().profile(domain, text)
    except Exception as exc:
        log.warning(f"SiteProfiler failed ({exc}) — using defaults")
        return fallback


# ── Background job ────────────────────────────────────────────────

async def _run_scrape(
    record: JobRecord,
    req: ScrapeRequest,
    browser_mgr: BrowserManager,
) -> None:
    record.status = "running"
    t0 = time.perf_counter()

    try:
        storage = LocalStorageManager(record.domain)
        limit   = None if req.max_pages == 0 else req.max_pages

        profile: Optional[SiteProfile] = None
        if req.mode == "blog":
            profile = await _detect_profile(req.url, record.domain)
            log.info(
                f"[{record.job_id}] Blog mode | niche={profile.niche} "
                f"| translate_lang={req.translate_lang}"
            )

        text_ext = TrafilaturaExtractor()
        img_ext  = PlaywrightImageExtractor()

        if req.mode == "blog":
            translator = GroqBlogLocalizer(target_lang=req.translate_lang) if req.translate else None
            strategy = BlogOnlyStrategy(
                storage=storage,
                blog_parser=PlaywrightBlogParser(),
                blog_fetcher=PlaywrightBlogFetcher(),
                prompt_engine=GroqPromptEngine(),
                site_profile=profile,
                translator=translator,
                translate=req.translate,
            )
        elif req.mode == "text":
            strategy = TextOnlyStrategy(text_ext, storage)
        elif req.mode == "image":
            strategy = ImageOnlyStrategy(img_ext, storage)
        else:  # hybrid
            strategy = HybridStrategy(text_ext, img_ext, storage)

        engine = CrawlerEngine(
            start_url=req.url,
            browser_mgr=browser_mgr,
            strategy=strategy,
            max_pages=limit,
            max_concurrency=settings.MAX_CONCURRENCY,
        )
        await engine.run()

        record.pages_crawled = len(engine.visited)
        record.status        = "done"
        record.finished_at   = datetime.now(timezone.utc).isoformat()
        record.duration_s    = round(time.perf_counter() - t0, 2)
        log.info(
            f"[{record.job_id}] Done — {record.pages_crawled} pages "
            f"in {record.duration_s}s"
        )

    except Exception as exc:
        record.status      = "error"
        record.error       = str(exc)
        record.finished_at = datetime.now(timezone.utc).isoformat()
        record.duration_s  = round(time.perf_counter() - t0, 2)
        log.error(f"[{record.job_id}] Scrape failed after {record.duration_s}s: {exc}")


# ── Router factory ────────────────────────────────────────────────

def make_router(browser_mgr: BrowserManager) -> APIRouter:

    @router.post(
        "", response_model=ScrapeResponse, status_code=202,
        summary="Start a crawl/scrape job",
    )
    async def start_scrape(req: ScrapeRequest, bg: BackgroundTasks):
        """
        Crawl a website and extract content as markdown.

        **Modes:**
        - `text` — extract clean text → `crawled_data/<domain>/text/`
        - `image` — download images → `crawled_data/<domain>/images/`
        - `hybrid` — text + images
        - `blog` — full blog pipeline: parse cards → fetch posts → translate → SEO prompts

        **Translation** is only applied in `blog` mode.
        Use `translate_lang` to pick any supported language (see GET /translate/languages).

        Returns 202 immediately. Poll `GET /scrape/jobs/{job_id}` for status.
        """
        model = settings.GROQ_MODEL_BN if req.use_fast_model else settings.GROQ_MODEL
        jid   = _make_job_id(req.url, req.mode)
        record = JobRecord(jid, req, model)
        _jobs[jid] = record

        bg.add_task(_run_scrape, record, req, browser_mgr)
        log.info(f"Job queued [{jid}] url={req.url} mode={req.mode} model={model}")

        return ScrapeResponse(
            message="Scrape job queued. Poll /scrape/jobs/{job_id} for status.",
            job_id=jid,
            url=req.url,
            mode=req.mode,
            translate=req.translate,
            translate_lang=req.translate_lang,
            model=model,
            docs=f"/scrape/jobs/{jid}",
        )

    @router.get("/jobs", summary="List all scrape jobs with full metadata")
    async def list_jobs():
        """Returns all jobs with status, timing, pages crawled, and model used."""
        return {
            "total": len(_jobs),
            "jobs":  {jid: r.to_dict() for jid, r in _jobs.items()},
        }

    @router.get("/jobs/{job_id}", summary="Get a specific scrape job")
    async def get_job(job_id: str):
        """Returns full metadata for a single job including error details if failed."""
        record = _jobs.get(job_id)
        if not record:
            raise HTTPException(
                status_code=404,
                detail=f"Job '{job_id}' not found. "
                       f"Active jobs: {list(_jobs.keys()) or 'none'}",
            )
        return record.to_dict()

    return router
