"""
Mandi (market) price lookup, backed by the data.gov.in "Variety-wise Daily
Market Prices Data of Commodity" (Agmarknet) API, with a small hardcoded
fallback dataset so the demo still works if the government API is slow,
rate-limited, or unreachable during judging.

NOTE ON THE LIVE API: this module was written from the publicly documented
shape of this dataset (resource id, field names below). I could not make a
live test call to api.data.gov.in from this build environment (outbound
network here is restricted to package registries), so if you get a 4xx/5xx
or an empty-but-should-have-data response, double check:
  - your key is active (data.gov.in keys can take a few minutes after signup)
  - the resource id is still current: search "Variety-wise Daily Market
    Prices Data of Commodity" on https://www.data.gov.in
  - the filter field names below (filters[state], filters[commodity], ...)
    against the "API" tab on that dataset's page -- data.gov.in occasionally
    tweaks field names.
"""

import os
import re
import requests

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_BASE = f"https://api.data.gov.in/resource/{RESOURCE_ID}"

# Common Hindi crop/state names -> English, so a Hindi-speaking farmer's
# input still matches the API's English commodity/state fields. Not
# exhaustive -- add to this as needed.
HI_EN_TERMS = {
    "गेहूं": "Wheat", "गेहू": "Wheat",
    "चावल": "Rice", "धान": "Paddy",
    "कपास": "Cotton",
    "प्याज": "Onion",
    "आलू": "Potato",
    "टमाटर": "Tomato",
    "मक्का": "Maize",
    "सरसों": "Mustard",
    "गन्ना": "Sugarcane",
    "सोयाबीन": "Soyabean",
    "पंजाब": "Punjab",
    "हरियाणा": "Haryana",
    "उत्तर प्रदेश": "Uttar Pradesh",
    "मध्य प्रदेश": "Madhya Pradesh",
    "महाराष्ट्र": "Maharashtra",
    "राजस्थान": "Rajasthan",
    "बिहार": "Bihar",
    "गुजरात": "Gujarat",
    "कर्नाटक": "Karnataka",
    "तमिलनाडु": "Tamil Nadu",
}

# Small offline fallback so the bot always has *something* to say even if
# the live API call fails. Prices are illustrative, not real-time.
MOCK_PRICES = [
    {"market": "Ludhiana", "district": "Ludhiana", "state": "Punjab", "commodity": "Wheat", "min_price": 2180, "max_price": 2260, "modal_price": 2220, "arrival_date": "demo-data"},
    {"market": "Karnal", "district": "Karnal", "state": "Haryana", "commodity": "Wheat", "min_price": 2150, "max_price": 2230, "modal_price": 2200, "arrival_date": "demo-data"},
    {"market": "Indore", "district": "Indore", "state": "Madhya Pradesh", "commodity": "Wheat", "min_price": 2100, "max_price": 2210, "modal_price": 2160, "arrival_date": "demo-data"},
    {"market": "Nashik", "district": "Nashik", "state": "Maharashtra", "commodity": "Onion", "min_price": 1200, "max_price": 1800, "modal_price": 1500, "arrival_date": "demo-data"},
    {"market": "Bengaluru", "district": "Bengaluru", "state": "Karnataka", "commodity": "Onion", "min_price": 1100, "max_price": 1650, "modal_price": 1400, "arrival_date": "demo-data"},
    {"market": "Agra", "district": "Agra", "state": "Uttar Pradesh", "commodity": "Potato", "min_price": 900, "max_price": 1250, "modal_price": 1100, "arrival_date": "demo-data"},
    {"market": "Rajkot", "district": "Rajkot", "state": "Gujarat", "commodity": "Cotton", "min_price": 6800, "max_price": 7400, "modal_price": 7100, "arrival_date": "demo-data"},
    {"market": "Guntur", "district": "Guntur", "state": "Andhra Pradesh", "commodity": "Cotton", "min_price": 6900, "max_price": 7500, "modal_price": 7200, "arrival_date": "demo-data"},
]


def _translate(term: str) -> str:
    return HI_EN_TERMS.get(term.strip(), term.strip())


def parse_query(text: str):
    """
    Parse free text like "wheat, punjab, ludhiana" or "गेहूं, पंजाब" into
    (crop, state, district). District is optional and may be None.
    """
    parts = [p.strip() for p in re.split(r"[,\n]", text) if p.strip()]
    parts = [_translate(p) for p in parts]
    crop = parts[0] if len(parts) > 0 else None
    state = parts[1] if len(parts) > 1 else None
    district = parts[2] if len(parts) > 2 else None
    return crop, state, district


def _fetch_live(crop: str, state: str, district: str = None, limit: int = 50):
    api_key = os.environ.get("DATA_GOV_IN_API_KEY")
    if not api_key:
        return None  # no key configured -> caller falls back to mock data

    params = {
        "api-key": api_key,
        "format": "json",
        "limit": limit,
    }
    if crop:
        params["filters[commodity]"] = crop
    if state:
        params["filters[state]"] = state
    if district:
        params["filters[district]"] = district

    resp = requests.get(API_BASE, params=params, timeout=8)
    resp.raise_for_status()
    data = resp.json()
    records = data.get("records", [])

    results = []
    for r in records:
        try:
            results.append({
                "market": r.get("market", "?"),
                "district": r.get("district", "?"),
                "state": r.get("state", "?"),
                "commodity": r.get("commodity", crop or "?"),
                "min_price": float(r.get("min_price", 0) or 0),
                "max_price": float(r.get("max_price", 0) or 0),
                "modal_price": float(r.get("modal_price", 0) or 0),
                "arrival_date": r.get("arrival_date", "?"),
            })
        except (TypeError, ValueError):
            continue
    return results


def _fetch_mock(crop: str, state: str, district: str = None):
    def matches(rec):
        ok = True
        if crop:
            ok = ok and crop.lower() in rec["commodity"].lower()
        if state:
            ok = ok and state.lower() in rec["state"].lower()
        if district:
            ok = ok and district.lower() in rec["district"].lower()
        return ok

    return [r for r in MOCK_PRICES if matches(r)]


def get_best_prices(crop: str, state: str, district: str = None, top_n: int = 3):
    """
    Returns (results, used_mock_data) where results is a list of up to
    top_n dicts sorted by modal_price descending (best price for the
    farmer to sell at, first).
    """
    results = None
    used_mock = False
    try:
        results = _fetch_live(crop, state, district)
    except (requests.RequestException, ValueError):
        results = None

    if not results:
        results = _fetch_mock(crop, state, district)
        used_mock = True

    results.sort(key=lambda r: r["modal_price"], reverse=True)
    return results[:top_n], used_mock


def format_results(results, used_mock: bool, lang: str = "en") -> str:
    if not results:
        if lang == "hi":
            return (
                "इस फसल/राज्य के लिए कोई भाव नहीं मिला। कृपया फसल और राज्य "
                "का अंग्रेज़ी नाम आज़माएं (जैसे Wheat, Punjab)।"
            )
        return (
            "No prices found for that crop/state. Try the English name "
            "of the crop and state (e.g. Wheat, Punjab)."
        )

    lines = []
    header = (
        "इन मंडियों में सबसे अच्छा भाव (₹/क्विंटल):" if lang == "hi"
        else "Best mandi prices found (₹/quintal):"
    )
    lines.append(header)
    for r in results:
        lines.append(
            f"• {r['market']} ({r['state']}): ₹{r['modal_price']:.0f} "
            f"(min ₹{r['min_price']:.0f} / max ₹{r['max_price']:.0f})"
        )
    if used_mock:
        note = (
            "\n⚠️ लाइव डेटा उपलब्ध नहीं था, ये उदाहरण के भाव हैं।"
            if lang == "hi"
            else "\n⚠️ Live data wasn't available, these are sample/demo prices."
        )
        lines.append(note)
    return "\n".join(lines)
