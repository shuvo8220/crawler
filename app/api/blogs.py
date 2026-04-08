"""
api/blogs.py
============
GET /blogs                  — all crawled pages (text + blogs subdirs)
GET /blogs/summarized       — summarized posts
GET /blogs/translated       — translated posts
GET /blogs/domains          — list all crawled domains with counts
GET /blogs/content          — read raw markdown content of a file
GET /blogs/{domain}         — all content for a specific domain
"""
from __future__ import annotations

import os
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger("API.Blogs")
router = APIRouter(prefix="/blogs", tags=["Blogs"])

# All subdirs that contain crawled content
_CONTENT_SUBDIRS = ["blogs", "text", "summarized"]


# ── Helpers ───────────────────────────────────────────────────────

def _list_domains() -> list[str]:
    base = settings.CRAWL_DIR
    if not os.path.isdir(base):
        return []
    return sorted([
        d for d in os.listdir(base)
        if os.path.isdir(os.path.join(base, d)) and not d.startswith("_")
    ])


def _read_frontmatter(path: str) -> dict:
    """Extract YAML-style frontmatter + first heading from a markdown file."""
    meta: dict = {"file": os.path.basename(path), "path": path}
    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
        meta["size_chars"] = len(content)
        meta["word_count"] = len(content.split())

        # Parse --- frontmatter ---
        fm_match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        if fm_match:
            for line in fm_match.group(1).splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    meta[k.strip()] = v.strip().strip('"')

        # Fallback title from first heading
        if "title" not in meta:
            h_match = re.search(r"^#+ (.+)$", content, re.MULTILINE)
            if h_match:
                meta["title"] = h_match.group(1).strip()

        # Fallback URL from **URL:** line
        if "url" not in meta:
            u_match = re.search(r"\*\*URL:\*\*\s*(https?://\S+)", content)
            if u_match:
                meta["url"] = u_match.group(1).strip()

        # Excerpt: first non-empty paragraph after frontmatter/heading
        if "excerpt" not in meta:
            body = re.sub(r"^---.*?---\n", "", content, flags=re.DOTALL)
            body = re.sub(r"^#+.+\n", "", body, count=1)
            body = re.sub(r"\*\*[^*]+\*\*[^\n]*\n", "", body)
            paras = [p.strip() for p in body.split("\n\n") if len(p.strip()) > 60]
            if paras:
                meta["excerpt"] = paras[0][:200].replace("\n", " ")

    except Exception as exc:
        log.warning(f"Could not read frontmatter from {path}: {exc}")
    return meta


def _collect_md_files(
    subdir: str,
    domain: Optional[str] = None,
    content_type: Optional[str] = None,
) -> list[dict]:
    results: list[dict] = []
    domains = [domain] if domain else _list_domains()
    for d in domains:
        folder = os.path.join(settings.CRAWL_DIR, d, subdir)
        if not os.path.isdir(folder):
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.endswith(".md"):
                continue
            fpath = os.path.join(folder, fname)
            meta = _read_frontmatter(fpath)
            meta["domain"]       = d
            meta["content_type"] = content_type or subdir
            results.append(meta)
    return results


def _collect_all(domain: Optional[str] = None) -> list[dict]:
    """Collect from blogs/, text/, summarized/ — deduplicate by file slug."""
    seen: set[str] = set()
    results: list[dict] = []
    for subdir in _CONTENT_SUBDIRS:
        for item in _collect_md_files(subdir, domain, content_type=subdir):
            key = f"{item['domain']}:{item['file']}"
            if key not in seen:
                seen.add(key)
                results.append(item)
    return results


# ── Response models ───────────────────────────────────────────────

class BlogListResponse(BaseModel):
    total: int
    domain_filter: Optional[str]
    items: list[dict]


class DomainSummary(BaseModel):
    domain: str
    total_pages: int
    blogs: int
    text_pages: int
    summarized: int
    translated: int


class ContentResponse(BaseModel):
    file: str
    domain: str
    content_type: str
    title: str
    content: str
    size_chars: int


# ── Endpoints ─────────────────────────────────────────────────────

@router.get("/domains", summary="List all crawled domains with page counts")
async def get_domains() -> list[DomainSummary]:
    """Returns all crawled domains with counts per content type."""
    result = []
    for d in _list_domains():
        base = os.path.join(settings.CRAWL_DIR, d)

        def _count(subdir: str) -> int:
            folder = os.path.join(base, subdir)
            if not os.path.isdir(folder):
                return 0
            return sum(1 for f in os.listdir(folder) if f.endswith(".md"))

        # Count translated (any blogs_* dir)
        tr_count = 0
        for sub in os.listdir(base):
            if sub.startswith("blogs_") and os.path.isdir(os.path.join(base, sub)):
                tr_count += _count(sub)

        blogs = _count("blogs")
        text  = _count("text")
        summ  = _count("summarized")
        result.append(DomainSummary(
            domain=d,
            total_pages=blogs + text + summ,
            blogs=blogs,
            text_pages=text,
            summarized=summ,
            translated=tr_count,
        ))
    return result


@router.get("/summarized", response_model=BlogListResponse,
            summary="List all summarized posts")
async def get_summarized(
    domain: Optional[str] = Query(None),
):
    items = _collect_md_files("summarized", domain, content_type="summarized")
    log.info(f"GET /blogs/summarized → {len(items)} (domain={domain})")
    return BlogListResponse(total=len(items), domain_filter=domain, items=items)


@router.get("/translated", response_model=BlogListResponse,
            summary="List all translated posts")
async def get_translated(
    domain: Optional[str] = Query(None),
):
    items: list[dict] = []
    domains = [domain] if domain else _list_domains()
    for d in domains:
        base = os.path.join(settings.CRAWL_DIR, d)
        if not os.path.isdir(base):
            continue
        for subdir in sorted(os.listdir(base)):
            if subdir.startswith("blogs_") and os.path.isdir(os.path.join(base, subdir)):
                lang_code = subdir.replace("blogs_", "")
                for item in _collect_md_files(subdir, d, content_type="translated"):
                    item["lang_code"] = lang_code
                    items.append(item)
    log.info(f"GET /blogs/translated → {len(items)} (domain={domain})")
    return BlogListResponse(total=len(items), domain_filter=domain, items=items)


@router.get("/content", summary="Read raw markdown content of a file",
            response_model=ContentResponse)
async def get_content(
    path: str = Query(..., description="Relative file path from crawled_data root"),
):
    """
    Returns the raw markdown content of a crawled file.
    Use the `path` field from any blog list response.
    """
    # Security: resolve and ensure it stays inside CRAWL_DIR
    safe_base = os.path.realpath(settings.CRAWL_DIR)
    full_path = os.path.realpath(path)
    if not full_path.startswith(safe_base):
        raise HTTPException(status_code=403, detail="Access denied.")
    if not os.path.isfile(full_path):
        raise HTTPException(status_code=404, detail=f"File not found: {path}")

    try:
        with open(full_path, encoding="utf-8") as f:
            content = f.read()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read file: {exc}")

    meta = _read_frontmatter(full_path)
    parts = full_path.replace(safe_base + os.sep, "").split(os.sep)
    domain       = parts[0] if len(parts) > 0 else ""
    content_type = parts[1] if len(parts) > 1 else "text"

    return ContentResponse(
        file=os.path.basename(full_path),
        domain=domain,
        content_type=content_type,
        title=meta.get("title", os.path.basename(full_path)),
        content=content,
        size_chars=len(content),
    )


@router.get("", response_model=BlogListResponse,
            summary="List all crawled content (blogs + text pages)")
async def get_blogs(
    domain: Optional[str] = Query(None),
    content_type: Optional[str] = Query(None, description="Filter: blogs | text | summarized"),
):
    """
    Returns all crawled content across blogs/, text/, and summarized/ subdirs.
    Use `content_type` to filter to a specific subdir.
    """
    if content_type and content_type in _CONTENT_SUBDIRS:
        items = _collect_md_files(content_type, domain, content_type=content_type)
    else:
        items = _collect_all(domain)
    log.info(f"GET /blogs → {len(items)} (domain={domain} type={content_type})")
    return BlogListResponse(total=len(items), domain_filter=domain, items=items)


@router.get("/{domain}", response_model=BlogListResponse,
            summary="All content for a specific domain")
async def get_blogs_by_domain(domain: str):
    base = os.path.join(settings.CRAWL_DIR, domain)
    if not os.path.isdir(base):
        raise HTTPException(
            status_code=404,
            detail=f"Domain '{domain}' not found. Run POST /scrape first.",
        )
    items = _collect_all(domain)
    log.info(f"GET /blogs/{domain} → {len(items)}")
    return BlogListResponse(total=len(items), domain_filter=domain, items=items)
