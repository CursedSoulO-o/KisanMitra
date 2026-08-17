"""
KisanMitra -- web app version.

Flask serves:
  - the static frontend (static/index.html, static/style.css, static/script.js)
  - a small JSON API the frontend calls:
      POST /api/price  { crop, state, district?, lang }  -> mandi prices
      POST /api/pest   { description, lang }             -> pest/disease remedy

API keys (Anthropic, data.gov.in) stay server-side here -- the browser never
sees them, it only talks to this Flask app.

Run locally:
    pip install -r requirements.txt
    cp .env.example .env   # then fill in your keys
    python app.py
    # open http://localhost:5000 in a browser
"""

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

import language_utils as lang_utils
import mandi_prices
import pest_advisor

load_dotenv()

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev")


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/price", methods=["POST"])
def api_price():
    data = request.get_json(silent=True) or {}
    crop = (data.get("crop") or "").strip()
    state = (data.get("state") or "").strip()
    district = (data.get("district") or "").strip() or None
    lang = data.get("lang") if data.get("lang") in ("en", "hi") else "en"

    if not crop or not state:
        return jsonify({
            "success": False,
            "error": "crop and state are required",
        }), 400

    try:
        results, used_mock = mandi_prices.get_best_prices(crop, state, district)
    except Exception as exc:  # noqa: BLE001 -- surface a friendly error either way
        return jsonify({
            "success": False,
            "error": lang_utils.t("price_lookup_error", lang),
            "detail": str(exc),
        }), 502

    message = mandi_prices.format_results(results, used_mock, lang)
    return jsonify({
        "success": True,
        "results": results,
        "used_mock": used_mock,
        "message": message,
    })


@app.route("/api/pest", methods=["POST"])
def api_pest():
    data = request.get_json(silent=True) or {}
    description = (data.get("description") or "").strip()
    lang = data.get("lang") if data.get("lang") in ("en", "hi") else None
    if lang is None:
        lang = "hi" if lang_utils.is_hindi(description) else "en"

    if not description:
        return jsonify({
            "success": False,
            "error": "description is required",
        }), 400

    try:
        reply = pest_advisor.get_remedy(description, lang)
    except Exception as exc:  # noqa: BLE001
        return jsonify({
            "success": False,
            "error": lang_utils.t("pest_lookup_error", lang),
            "detail": str(exc),
        }), 502

    return jsonify({"success": True, "reply": reply, "lang": lang})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
