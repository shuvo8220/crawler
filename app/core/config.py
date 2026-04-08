"""
core/config.py
==============
All settings loaded from environment / .env file.
No external requirements.txt — dependencies installed inline at startup.
"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ───────────────────────────────────────────────────────────
    APP_NAME: str  = "EnterpriseCrawler"
    VERSION: str   = "5.0.0"
    CRAWL_DIR: str = "crawled_data"

    # ── Browser ───────────────────────────────────────────────────────
    MAX_CONCURRENCY: int = 5
    TIMEOUT: int         = 30_000        # ms (was 60s)
    HEADLESS: bool       = True
    USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

 # second key for blog_bn (avoids rate limit)
    GROQ_MODEL: str     = "openai/gpt-oss-120b"
    GROQ_MODEL_BN: str  = "openai/gpt-oss-20b"   # faster model for localization
    GROQ_BASE_URL: str  = "https://api.groq.com/openai/v1"

    class Config:
        env_file = ".env"



settings = Settings()
os.makedirs(settings.CRAWL_DIR, exist_ok=True)

# Warn at startup if no API key is configured
if not settings.GROQ_API_KEY:
    import warnings
    warnings.warn(
        "GROQ_API_KEY is not set. LLM features (profiling, translation, "
        "summarization, prompts) will be skipped or use fallbacks.",
        RuntimeWarning,
        stacklevel=2,
    )
