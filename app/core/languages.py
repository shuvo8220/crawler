"""
core/languages.py
=================
Supported language registry for translation.
Covers English, Bengali, major European and Middle-Eastern languages.
"""
from __future__ import annotations

# lang_code -> (display_name, native_name, script_hint)
SUPPORTED_LANGUAGES: dict[str, tuple[str, str, str]] = {
    # Default
    "en": ("English",    "English",    "latin"),
    "bn": ("Bengali",    "বাংলা",       "bengali"),
    # European
    "fr": ("French",     "Français",   "latin"),
    "de": ("German",     "Deutsch",    "latin"),
    "es": ("Spanish",    "Español",    "latin"),
    "it": ("Italian",    "Italiano",   "latin"),
    "pt": ("Portuguese", "Português",  "latin"),
    "nl": ("Dutch",      "Nederlands", "latin"),
    "pl": ("Polish",     "Polski",     "latin"),
    "ru": ("Russian",    "Русский",    "cyrillic"),
    "tr": ("Turkish",    "Türkçe",     "latin"),
    "sv": ("Swedish",    "Svenska",    "latin"),
    "da": ("Danish",     "Dansk",      "latin"),
    "fi": ("Finnish",    "Suomi",      "latin"),
    "ro": ("Romanian",   "Română",     "latin"),
    "cs": ("Czech",      "Čeština",    "latin"),
    "hu": ("Hungarian",  "Magyar",     "latin"),
    "el": ("Greek",      "Ελληνικά",   "greek"),
    # Middle East
    "ar": ("Arabic",     "العربية",    "arabic"),
    "fa": ("Persian",    "فارسی",      "arabic"),
    "he": ("Hebrew",     "עברית",      "hebrew"),
    "ur": ("Urdu",       "اردو",       "arabic"),
    "ku": ("Kurdish",    "Kurdî",      "latin"),
}

LANG_NAMES = {code: name for code, (name, _, _) in SUPPORTED_LANGUAGES.items()}


def validate_lang(code: str) -> str:
    """Raise ValueError if lang code is not supported."""
    code = code.lower().strip()
    if code not in SUPPORTED_LANGUAGES:
        supported = ", ".join(sorted(SUPPORTED_LANGUAGES.keys()))
        raise ValueError(f"Unsupported language '{code}'. Supported: {supported}")
    return code


def lang_display(code: str) -> str:
    entry = SUPPORTED_LANGUAGES.get(code)
    if not entry:
        return code
    name, native, _ = entry
    return f"{name} ({native})"
