"""
services/browser_mgr.py
=======================
Playwright browser lifecycle manager.
Auto-starts if not already running (safe for background tasks).
"""
from __future__ import annotations

import asyncio
from playwright.async_api import async_playwright, Browser, BrowserContext, Playwright

from app.core.config import settings
from app.core.logger import get_logger

log = get_logger("BrowserManager")


class BrowserManager:
    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._lock = asyncio.Lock()
        self._started = False

    async def start(self) -> None:
        async with self._lock:
            if self._started:
                return
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=settings.HEADLESS,
                args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
            )
            self._started = True
            log.info("Browser started.")

    async def stop(self) -> None:
        async with self._lock:
            if self._browser:
                await self._browser.close()
            if self._playwright:
                await self._playwright.stop()
            self._started = False
            log.info("Browser stopped.")

    async def get_context(self) -> BrowserContext:
        """Returns a new browser context. Auto-starts browser if needed."""
        if not self._started:
            log.warning("BrowserManager not started — auto-starting now.")
            await self.start()
        return await self._browser.new_context(  # type: ignore[union-attr]
            user_agent=settings.USER_AGENT,
            viewport={"width": 1920, "height": 1080},
        )
