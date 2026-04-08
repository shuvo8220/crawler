"""
main.py — EnterpriseCrawler v5.0
=================================
FastAPI application entry point.
Mounts all API routers and manages browser lifecycle.
"""
from __future__ import annotations

import sys
import asyncio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logger import get_logger
from app.services.browser_mgr import BrowserManager

# ── API routers ───────────────────────────────────────────────────
from app.api import scrape as scrape_module
from app.api import translate, summarize, blogs, images, config as config_module

log = get_logger("Main")

# ── Browser lifecycle ─────────────────────────────────────────────
browser_mgr = BrowserManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    await browser_mgr.start()
    yield
    await browser_mgr.stop()
    log.info("Shutdown complete.")


# ── App ───────────────────────────────────────────────────────────
app = FastAPI(
    title=f"{settings.APP_NAME} v{settings.VERSION}",
    description=(
        "Multi-language blog crawler, translator, and summarizer.\n\n"
        "Supports: English, Bengali, European (FR/DE/ES/IT/PT/NL/PL/RU/TR/SV/DA/FI/RO/CS/HU/EL), "
        "Middle-Eastern (AR/FA/HE/UR/KU)."
    ),
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Mount routers ─────────────────────────────────────────────────
app.include_router(scrape_module.make_router(browser_mgr))
app.include_router(translate.router)
app.include_router(summarize.router)
app.include_router(blogs.router)
app.include_router(images.router)
app.include_router(config_module.router)


# ── Global error handlers ─────────────────────────────────────────

@app.exception_handler(422)
async def validation_error_handler(request: Request, exc):
    log.warning(f"422 Validation error on {request.url.path}: {exc}")
    return JSONResponse(
        status_code=422,
        content={"error": "Validation failed", "detail": str(exc)},
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    log.error(f"500 Internal error on {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


# ── Health ────────────────────────────────────────────────────────

@app.get("/health", tags=["System"], summary="Health check")
async def health():
    """Returns service status, version, and configured model."""
    return {
        "status":  "ok",
        "version": settings.VERSION,
        "model":   settings.GROQ_MODEL,
        "api_key_configured": bool(settings.GROQ_API_KEY),
    }


@app.get("/", tags=["System"], summary="API index")
async def index():
    return {
        "service": settings.APP_NAME,
        "version": settings.VERSION,
        "docs":    "/docs",
        "endpoints": {
            "POST /scrape":                        "Crawl a website",
            "GET  /scrape/jobs":                   "List scrape job statuses",
            "POST /translate":                     "Translate blog/text to any language",
            "GET  /translate/languages":           "List supported languages",
            "POST /summarize":                     "Summarize blog/text",
            "GET  /blogs":                         "List all crawled blogs",
            "GET  /blogs/summarized":              "List summarized blogs",
            "GET  /blogs/translated":              "List translated blogs",
            "GET  /blogs/{domain}":                "List blogs for a domain",
            "GET  /images":                        "List all downloaded images",
            "GET  /images/{domain}/{filename}":    "Serve an image",
            "GET  /config/schema":                 "Blog settings JSON schema",
            "GET  /config/blog-settings":          "Get global blog settings",
            "POST /config/blog-settings":          "Set global blog settings",
            "GET  /config/blog-settings/{domain}": "Get domain blog settings",
            "POST /config/blog-settings/{domain}": "Set domain blog settings",
        },
    }


# ── Dev runner ────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8070, reload=False)
