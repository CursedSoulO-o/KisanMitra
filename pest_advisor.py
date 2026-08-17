"""
Pest / disease remedy generation using Claude.

The farmer describes a crop + symptom in free text (English or Hindi) and
we ask Claude for a short, practical, locally-available remedy -- biased
towards low-cost/organic options (neem, traps, companion planting, etc.)
since that's most realistic for smallholder farmers, while still flagging
when a problem sounds serious enough to see a local Krishi Vigyan Kendra /
agricultural extension officer in person.
"""

import os
from anthropic import Anthropic

_client = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        _client = Anthropic(api_key=api_key)
    return _client


SYSTEM_PROMPT = """You are KisanMitra, a friendly agricultural assistant for \
smallholder Indian farmers, delivering advice over WhatsApp.

Rules:
- Reply in the SAME language the farmer used (Hindi in Devanagari script, or \
English). If mixed, prefer Hindi.
- Keep the whole reply under ~80 words -- this is a WhatsApp message, not an \
essay. No headers, no markdown tables.
- Prioritize low-cost, locally available remedies an Indian smallholder \
farmer can actually get: neem oil/neem cake, cow urine/dung-based sprays, \
soap-water sprays, sticky/pheromone traps, crop rotation, companion \
planting, removing/burning affected parts, etc. Only mention a chemical \
pesticide as a last-resort option, generically (e.g. "a recommended \
insecticide"), never a specific brand.
- If the description suggests something serious (widespread crop failure, \
possible disease outbreak, or you are genuinely unsure), say so plainly and \
recommend visiting the local Krishi Vigyan Kendra (KVK) or calling the \
Kisan Call Centre (toll-free 1800-180-1551) for confirmation -- don't just \
guess.
- Be warm and direct, like a knowledgeable neighbor, not a formal report.
- If the message doesn't actually describe a crop/pest problem, ask one \
short clarifying question instead of guessing.
"""


def get_remedy(user_message: str, lang: str = "en") -> str:
    client = _get_client()
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

    lang_hint = (
        "The farmer wrote in Hindi -- reply in Hindi (Devanagari)."
        if lang == "hi"
        else "The farmer wrote in English -- reply in English."
    )

    response = client.messages.create(
        model=model,
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"{lang_hint}\n\nFarmer's message: {user_message}",
            }
        ],
    )

    parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
    return "\n".join(parts).strip() or (
        "माफ़ करें, कोई सलाह नहीं बना पाया।" if lang == "hi" else "Sorry, couldn't generate advice."
    )
