from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Iterable

from django.conf import settings

from .scheme_registry import Scheme, iter_schemes

logger = logging.getLogger(__name__)

_WS_RE = re.compile(r"\s+")

_MAX_USER_CHARS = 8000
_MAX_HISTORY_TURNS = 24

# If Gemini quota/rate-limit is hit, avoid spamming the API.
_GEMINI_DISABLED_UNTIL = 0.0

# --- Keyword fallback (used when Gemini is off or errors) ---


def _norm(text: str) -> str:
    return _WS_RE.sub(" ", text.strip().lower())


@dataclass(frozen=True, slots=True)
class ChatTurn:
    role: str  # "user" | "assistant"
    content: str


def suggest_schemes_by_query(query: str, schemes: Iterable[Scheme]) -> list[Scheme]:
    q = _norm(query)
    if not q:
        return []

    q_tokens = set(q.split())
    matches: list[tuple[int, Scheme]] = []
    for s in schemes:
        hay = " ".join([s.slug, s.title, s.summary, *(s.tags or [])]).lower()
        score = 0
        for tok in q_tokens:
            if tok and tok in hay:
                score += 1
        if score:
            matches.append((score, s))

    matches.sort(key=lambda x: (-x[0], x[1].title))
    return [s for _, s in matches[:5]]


def _generate_reply_rules(user_message: str) -> str:
    q = _norm(user_message)
    q_tokens = set(q.split())

    if any(x in q_tokens for x in ["hi", "hello", "hey"]) or "good morning" in q or "good evening" in q:
        return (
            "Hi! I can help with general questions and with the demo schemes in SchemeHub. "
            "Ask anything, or say 'education', 'farmer', 'pension', or open the Eligibility Checker."
        )

    if "how to use" in q or "help" in q_tokens or "what can you do" in q:
        return (
            "You can ask general questions or scheme-related ones, for example:\n"
            "- Scholarships for students\n"
            "- Support for farmers\n"
            "- Pensions for seniors\n\n"
            "For exact eligibility in this app, use the Eligibility Checker (/checker/)."
        )

    if any(x in q_tokens for x in ["eligibility", "eligible", "qualify"]):
        return (
            "For exact eligibility in this app, open the Eligibility Checker at /checker/ "
            "and submit your details."
        )

    suggestions = suggest_schemes_by_query(q, iter_schemes())
    if suggestions:
        lines = ["Here are some schemes in this demo catalog that match your keywords:"]
        for s in suggestions:
            lines.append(f"- {s.title} (details: /scheme/{s.slug}/)")
        lines.append("For personalized eligibility, use the Eligibility Checker.")
        return "\n".join(lines)

    return (
        "I couldn't match that to the demo scheme list. Try keywords like 'student', 'farmer', 'women', 'pension', "
        "or use the Eligibility Checker at /checker/."
    )


def _maybe_rule_reply(user_message: str) -> str | None:
    """
    Returns a rule-based reply for common intents.

    When Gemini is enabled, we still prefer rules for predictable/helpful UX.
    """
    q = _norm(user_message)
    q_tokens = set(q.split())

    if any(x in q_tokens for x in ["hi", "hello", "hey"]) or "good morning" in q or "good evening" in q:
        return _generate_reply_rules(user_message)

    if "how to use" in q or "help" in q_tokens or "what can you do" in q:
        return _generate_reply_rules(user_message)

    if any(x in q_tokens for x in ["eligibility", "eligible", "qualify"]):
        return _generate_reply_rules(user_message)

    # Only trigger deterministic catalog suggestions when the message includes
    # strong scheme intent keywords; otherwise, let Gemini answer naturally.
    strong_tokens = {
        "student",
        "scholarship",
        "education",
        "farmer",
        "pension",
        "senior",
        "women",
        "entrepreneurship",
        "entrepreneur",
        "grant",
        "business",
        "farmer",
    }
    if q_tokens & strong_tokens:
        suggestions = suggest_schemes_by_query(q, iter_schemes())
        if suggestions:
            # Return a deterministic scheme suggestion reply rather than asking Gemini.
            lines = ["Here are some schemes in this demo catalog that match your keywords:"]
            for s in suggestions:
                lines.append(f"- {s.title} (details: /scheme/{s.slug}/)")
            lines.append("For personalized eligibility, use the Eligibility Checker.")
            return "\n".join(lines)

    return None


# --- Gemini ---


def _schemes_catalog_text() -> str:
    parts: list[str] = []
    schemes = list(iter_schemes())
    # Keep prompt small even if the catalog is large.
    max_items = 30
    for s in schemes[:max_items]:
        bits = [
            f"**{s.title}** (slug: `{s.slug}`)",
            f"Summary: {s.summary}",
        ]
        if s.tags:
            bits.append("Tags: " + ", ".join(s.tags))
        if s.benefits:
            bits.append("Benefits: " + "; ".join(s.benefits))
        if s.required_documents:
            bits.append("Documents: " + "; ".join(s.required_documents))
        if s.official_link:
            bits.append(f"Official link: {s.official_link}")
        parts.append("\n".join(bits))
    if len(schemes) > max_items:
        parts.append(f"...and {len(schemes) - max_items} more schemes in the catalog.")
    return "\n\n".join(parts)


def _system_instruction() -> str:
    catalog = _schemes_catalog_text()
    return f"""You are **SchemeHub Assistant**, a helpful chat assistant for a demo web app about government welfare schemes.

You can answer **general knowledge questions** as well as questions about the **schemes listed below**. Be accurate, concise, and friendly. Use plain text (no Markdown headings). You may use short bullet lines with "-" when listing steps.

**Important boundaries**
- You are not a lawyer, doctor, or government officer. Do not claim official approval. For real applications, users must follow official portals and notices.
- For **personal eligibility** in this app, tell users to use the **Eligibility Checker** at path `/checker/` (same site).
- When mentioning a scheme from the catalog, you may reference its slug path like `/scheme/<slug>/` when helpful.

**Schemes in this app (demo data — may not reflect live government programs):**

{catalog}
"""


def _session_to_gemini_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for turn in history[-_MAX_HISTORY_TURNS:]:
        role = turn.get("role")
        content = (turn.get("content") or "")[:_MAX_USER_CHARS]
        if not content.strip():
            continue
        if role == "user":
            out.append({"role": "user", "parts": [content]})
        elif role == "assistant":
            out.append({"role": "model", "parts": [content]})
    return out


def _generate_reply_gemini(user_message: str, *, history: list[dict[str, Any]]) -> str:
    import google.generativeai as genai

    api_key = (getattr(settings, "GEMINI_API_KEY", None) or "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set")

    model_name = (getattr(settings, "GEMINI_MODEL", None) or "gemini-2.0-flash").strip()
    genai.configure(api_key=api_key)

    model = genai.GenerativeModel(
        model_name=model_name,
        system_instruction=_system_instruction(),
    )

    gemini_history = _session_to_gemini_history(history)
    chat = model.start_chat(history=gemini_history)
    response = chat.send_message(user_message[:_MAX_USER_CHARS])

    try:
        text = (response.text or "").strip()
    except (ValueError, AttributeError):
        text = ""
    if not text:
        return (
            "I couldn’t produce a reply (content may have been blocked). "
            "Try a shorter question, or rephrase without sensitive personal data."
        )
    return text


def generate_reply(user_message: str, *, history: list[dict[str, Any]] | None = None) -> str:
    """
    Main reply: uses Gemini when GEMINI_API_KEY is set, otherwise rule-based fallback.
    `history` should be prior turns only (not including the current user message).
    """
    history = history or []
    msg = (user_message or "").strip()
    if not msg:
        return "Please enter a message."

    api_key = (getattr(settings, "GEMINI_API_KEY", None) or "").strip()
    if api_key:
        rule_reply = _maybe_rule_reply(msg)
        if rule_reply:
            return rule_reply

        global _GEMINI_DISABLED_UNTIL
        now = time.time()
        if now < _GEMINI_DISABLED_UNTIL:
            return _generate_reply_rules(msg)

        try:
            return _generate_reply_gemini(msg, history=history)
        except Exception as exc:
            text = str(exc).lower()
            if "quota" in text or "rate limit" in text or "429" in text or "resourceexhausted" in text:
                # Cooldown long enough to be helpful, short enough to recover quickly.
                _GEMINI_DISABLED_UNTIL = time.time() + 120.0
            logger.exception("Gemini chat failed; using rule-based fallback.")
            return _generate_reply_rules(msg)

    # Gemini not configured; use rules only.
    return _generate_reply_rules(msg)
