# KisanMitra — web app for farmers

A hackathon project: a small web app that helps farmers with two things:

1. **Mandi prices** — best current market price for a crop, pulled from the
   government's [data.gov.in Agmarknet dataset](https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)
   (with a small offline sample-data fallback so the demo never goes blank).
2. **Pest / disease help** — the farmer describes a problem in free text
   (English or Hindi) and Claude generates a short, practical, low-cost
   remedy suggestion.

Bilingual UI (English / Hindi toggle). Animated, mobile-friendly, Flexbox
layout, no frontend framework — plain HTML/CSS/JS talking to a small Flask
API.

## Project files

```
app.py             Flask app: serves the frontend + a small JSON API
mandi_prices.py     Agmarknet API client + mock fallback + result formatting
pest_advisor.py     Claude API wrapper for pest/disease remedies
language_utils.py   Hindi/English detection + a couple of bilingual error strings
requirements.txt
.env.example        copy to .env and fill in keys
static/
  index.html         page structure (bilingual via data-en/data-hi attributes)
  style.css          Flexbox layout, agri green/gold palette, animations
  script.js          tab switching, language toggle, API calls, result rendering
```

Why keep a backend at all instead of a single static HTML file: the pest
advice calls Claude, and prices call data.gov.in — both need an API key.
Keeping those calls server-side means the keys never end up visible in the
browser's network tab / page source.

## 1. Get your free API keys

**Anthropic** (for Claude, powering the pest advice)
1. Sign up at https://console.anthropic.com and create an API key.
2. Costs a small amount per call once any free credits run out — fine for a
   hackathon demo, not literally free ongoing.

**data.gov.in** (for live mandi prices) — optional
1. Register at https://www.data.gov.in/user/register (free).
2. Go to "My Account" → generate an API key.
3. If you skip this, the app still works — it just always shows the small
   built-in sample price dataset. Handy if the government API is flaky
   during judging.

## 2. Run it

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# now edit .env and paste in your ANTHROPIC_API_KEY (and DATA_GOV_IN_API_KEY if you have one)
python app.py
```

Open **http://localhost:5000** in a browser. That's it — no ngrok, no
Twilio sandbox, no phone needed. If you want to demo it from another
device (a judge's phone, say) on the same network, use your machine's LAN
IP instead of `localhost`, e.g. `http://192.168.1.23:5000`.

## API endpoints (if you want to extend the frontend)

`POST /api/price`
```json
{ "crop": "Wheat", "state": "Punjab", "district": "Ludhiana", "lang": "en" }
```
→ `{ "success": true, "results": [...], "used_mock": false, "message": "..." }`

`POST /api/pest`
```json
{ "description": "cotton, small white insects under the leaves", "lang": "en" }
```
→ `{ "success": true, "reply": "...", "lang": "en" }`

Both accept `"lang": "en" | "hi"`; `/api/pest` will also auto-detect Hindi
from the text if `lang` is omitted.

## Known limitations (worth mentioning in your demo / judging notes)

- **Mandi price data**: the Agmarknet API integration was written from the
  publicly documented dataset shape but hasn't been live-tested against
  `api.data.gov.in` (outbound network was restricted in the build
  sandbox). If live calls error out or come back empty, check the filter
  field names against the "API" tab on the dataset's data.gov.in page —
  the built-in sample-data fallback keeps the demo working either way.
- **Hindi crop/state matching**: there's a small hardcoded Hindi→English
  dictionary in `mandi_prices.py` for common crops/states (wheat, rice,
  Punjab, etc.) since the government dataset itself is in English. Add
  more entries there if a judge tries a crop/state that isn't mapped yet.
- **Pest advice is AI-generated, not verified agronomy** — good for a demo,
  but say so if anyone asks; it's not a substitute for an actual
  agricultural extension officer. The prompt tells Claude to flag anything
  that sounds serious and suggest visiting a Krishi Vigyan Kendra instead
  of guessing.
- No rate limiting / auth on the API routes (fine for a local demo; add
  before any real deployment, especially since `/api/pest` costs you money
  per call).
- No database — nothing is saved between requests, each lookup is
  stateless.

## Ideas if you have extra time

- Add a 3rd card: weather advisory for the farmer's district.
- Cache mandi price API responses for a few minutes to avoid hitting rate
  limits if multiple judges test at once.
- Add a simple price-comparison bar chart across markets (Chart.js from
  cdnjs would drop in easily).
- Deploy to Render/Railway/Fly.io for a stable demo URL instead of running
  locally.
