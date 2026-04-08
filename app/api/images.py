"""
api/images.py
=============
GET /images              — list all downloaded images across all domains
GET /images/{domain}     — list images for a specific domain
GET /images/{domain}/{filename} — serve an image file
"""
from __future__ import annotations

import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger("API.Images")
router = APIRouter(prefix="/images", tags=["Images"])

_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"}


# ── Helpers ───────────────────────────────────────────────────────

def _list_domains() -> list[str]:
    base = settings.CRAWL_DIR
    if not os.path.isdir(base):
        return []
    return [
        d for d in os.listdir(base)
        if os.path.isdir(os.path.join(base, d)) and not d.startswith("_")
    ]


def _collect_images(domain: Optional[str] = None) -> list[dict]:
    results: list[dict] = []
    domains = [domain] if domain else _list_domains()
    for d in domains:
        folder = os.path.join(settings.CRAWL_DIR, d, "images")
        if not os.path.isdir(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in _IMAGE_EXTS:
                continue
            fpath = os.path.join(folder, fname)
            stat  = os.stat(fpath)
            results.append({
                "domain":    d,
                "filename":  fname,
                "size_bytes": stat.st_size,
                "url":       f"/images/{d}/{fname}",
            })
    return results


# ── Response models ───────────────────────────────────────────────

class ImageListResponse(BaseModel):
    total: int
    domain_filter: Optional[str]
    items: list[dict]


# ── Endpoints ─────────────────────────────────────────────────────

@router.get("", response_model=ImageListResponse,
            summary="List all downloaded images")
async def list_all_images(
    domain: Optional[str] = Query(None, description="Filter by domain"),
):
    """Returns metadata for all images downloaded during crawl jobs."""
    items = _collect_images(domain)
    log.info(f"GET /images → {len(items)} images (domain={domain})")
    return ImageListResponse(total=len(items), domain_filter=domain, items=items)


@router.get("/{domain}", response_model=ImageListResponse,
            summary="List images for a specific domain")
async def list_domain_images(domain: str):
    """Returns all images downloaded for a given domain."""
    folder = os.path.join(settings.CRAWL_DIR, domain, "images")
    if not os.path.isdir(folder):
        raise HTTPException(
            status_code=404,
            detail=f"No images found for domain '{domain}'. "
                   f"Run POST /scrape with mode=image or mode=hybrid first.",
        )
    items = _collect_images(domain)
    log.info(f"GET /images/{domain} → {len(items)} images")
    return ImageListResponse(total=len(items), domain_filter=domain, items=items)


@router.get("/{domain}/{filename}",
            summary="Serve a downloaded image file",
            response_class=FileResponse)
async def serve_image(domain: str, filename: str):
    """
    Serve a specific downloaded image.
    Use the `url` field from the list endpoints to construct this path.
    """
    # Security: prevent path traversal
    if ".." in domain or ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Invalid path.")

    ext = os.path.splitext(filename)[1].lower()
    if ext not in _IMAGE_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    fpath = os.path.join(settings.CRAWL_DIR, domain, "images", filename)
    if not os.path.isfile(fpath):
        raise HTTPException(
            status_code=404,
            detail=f"Image '{filename}' not found for domain '{domain}'.",
        )

    media_types = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png",  ".gif": "image/gif",
        ".webp": "image/webp", ".avif": "image/avif",
    }
    return FileResponse(fpath, media_type=media_types.get(ext, "application/octet-stream"))
