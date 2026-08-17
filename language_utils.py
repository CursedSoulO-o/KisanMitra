"""
Small helpers for detecting whether incoming text is Hindi (Devanagari
script) or English, plus the couple of bilingual error strings the backend
needs. Most UI copy now lives in the frontend (static/index.html /
script.js) since this is a web app, not a chat bot -- this module just
covers what the API layer itself needs to say.
"""

import re

DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")


def is_hindi(text: str) -> bool:
    """Return True if the text contains Devanagari script characters."""
    if not text:
        return False
    return bool(DEVANAGARI_RE.search(text))


STRINGS = {
    "price_lookup_error": {
        "en": (
            "Couldn't fetch mandi prices right now (the government data "
            "source may be slow or unavailable). Please try again shortly."
        ),
        "hi": (
            "अभी मंडी भाव नहीं मिल पाया (सरकारी डेटा स्रोत धीमा या अनुपलब्ध हो सकता है)। "
            "कृपया थोड़ी देर बाद फिर कोशिश करें।"
        ),
    },
    "pest_lookup_error": {
        "en": "Couldn't generate advice right now, please try again in a moment.",
        "hi": "अभी सलाह नहीं दे पाया, कृपया थोड़ी देर बाद फिर कोशिश करें।",
    },
}


def t(key: str, lang: str) -> str:
    """Look up a bilingual string, falling back to English."""
    entry = STRINGS.get(key, {})
    return entry.get(lang, entry.get("en", ""))
