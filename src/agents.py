"""
Agent functions for the triage pipeline: classify, draft, verify.

Each function calls a real LLM when a key is available, and falls back to a
deterministic heuristic otherwise so the pipeline runs end to end without
one. The fallback exists for reproducible offline testing, not as a
substitute for a real model in production use.

Provider priority: GEMINI_API_KEY (Google AI Studio's free tier, no credit
card required) is tried first, then ANTHROPIC_API_KEY if set, then the
heuristic fallback. Get a free Gemini key at https://aistudio.google.com.
"""

import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

CATEGORIES = ["account_access", "billing", "technical_issue", "feature_request", "general_inquiry"]

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

_anthropic_client = None


def _call_gemini(system, user, max_tokens=500):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    response = requests.post(
        GEMINI_URL,
        params={"key": api_key},
        json={
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": max_tokens},
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _get_anthropic_client():
    global _anthropic_client
    if _anthropic_client is not None:
        return _anthropic_client
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    import anthropic
    _anthropic_client = anthropic.Anthropic(api_key=api_key)
    return _anthropic_client


def _call_anthropic(system, user, max_tokens=500):
    client = _get_anthropic_client()
    if client is None:
        return None
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(block.text for block in response.content if block.type == "text")


def _call_llm(system, user, max_tokens=500):
    for call in (_call_gemini, _call_anthropic):
        try:
            result = call(system, user, max_tokens)
        except (requests.RequestException, KeyError, IndexError):
            result = None
        if result:
            return result
    return None


CATEGORY_KEYWORDS = {
    "account_access": ["log in", "login", "password", "locked", "2fa", "authentication", "access my account"],
    "billing": ["charge", "invoice", "refund", "billing", "payment", "subscription", "receipt", "currency"],
    "technical_issue": ["error", "bug", "crash", "fails", "failing", "timeout", "500", "api", "webhook", "sync"],
    "feature_request": ["would be great", "any plans", "could you add", "requesting", "please consider", "feature"],
    "general_inquiry": ["difference between", "do you offer", "what are", "is there a limit", "how do i", "where can i"],
}


def classify_ticket(text):
    system = (
        "You are a support ticket classifier. Respond with strict JSON only: "
        '{"category": "...", "urgency": "..."}. '
        f"category must be one of {CATEGORIES}. urgency must be one of [low, medium, high]."
    )
    result = _call_llm(system, text, max_tokens=100)
    if result:
        try:
            parsed = json.loads(re.search(r"\{.*\}", result, re.DOTALL).group())
            if parsed["category"] in CATEGORIES:
                return parsed["category"], parsed.get("urgency", "medium")
        except (AttributeError, KeyError, json.JSONDecodeError):
            pass

    text_lower = text.lower()
    best_category = "general_inquiry"
    best_score = 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > best_score:
            best_score = score
            best_category = category
    urgency = "high" if best_category in ("account_access", "technical_issue") else "medium"
    return best_category, urgency


def draft_response(ticket_text, retrieved_docs):
    context = "\n\n".join(f"[{d['doc_name']}]\n{d['text']}" for d in retrieved_docs)
    system = (
        "You are a support agent. Draft a short, direct reply to the customer ticket using only "
        "the provided knowledge base context. If the context does not clearly answer the ticket, "
        "say you are escalating to a human agent instead of guessing."
    )
    user = f"Ticket:\n{ticket_text}\n\nKnowledge base context:\n{context}"
    result = _call_llm(system, user, max_tokens=300)
    if result:
        return result.strip()

    if retrieved_docs and retrieved_docs[0]["score"] > 0.1:
        top_doc = retrieved_docs[0]["text"].strip().split("\n\n")[1][:280]
        return f"Thanks for reaching out. {top_doc}"
    return "Escalating to a human agent, as I could not find a confident answer in the knowledge base."


def verify_response(draft, retrieved_docs):
    context = "\n\n".join(d["text"] for d in retrieved_docs)
    system = (
        "You check whether a draft support reply is fully supported by the given context. "
        'Respond with strict JSON only: {"confidence": <float 0-1>, "reason": "..."}. '
        "Confidence should be low if the draft states anything not backed by the context."
    )
    user = f"Draft reply:\n{draft}\n\nContext:\n{context}"
    result = _call_llm(system, user, max_tokens=150)
    if result:
        try:
            parsed = json.loads(re.search(r"\{.*\}", result, re.DOTALL).group())
            return float(parsed["confidence"]), parsed.get("reason", "")
        except (AttributeError, KeyError, ValueError, json.JSONDecodeError):
            pass

    if "escalating to a human agent" in draft.lower():
        return 0.2, "draft indicates no confident answer was found"
    best_score = max((d["score"] for d in retrieved_docs), default=0.0)
    confidence = min(0.95, best_score * 1.8)
    return round(confidence, 2), "heuristic score based on retrieval similarity"
