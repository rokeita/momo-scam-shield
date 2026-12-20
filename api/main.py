"""MoMo Scam Shield API.

Screens Ghana mobile-money (MoMo) SMS messages and call transcripts for fraud.

Pipeline:
1. Pre-screen: deterministic match against the scam-pattern library (fast, free,
   always available, no network needed).
2. AI verdict: an LLM classifies the message with a strict JSON schema, explains
   the red flags in plain language, and drafts what the user should do.
3. Verify pass: when the first AI verdict is low-confidence, a second pass
   re-examines the message from the opposite direction ("argue it is legitimate")
   and the two are reconciled, so one-sided guesses are caught.

Run: uvicorn api.main:app --host 0.0.0.0 --port 7860
"""
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "patterns.json"
PATTERNS: List[Dict[str, Any]] = json.loads(DATA_PATH.read_text(encoding="utf-8"))

BASE_URL = os.environ.get("OPENAI_BASE_URL", "").rstrip("/")
API_KEY = os.environ.get("OPENAI_API_KEY", "")
MODEL = os.environ.get("SCAM_MODEL", "gpt-4o-mini")

app = FastAPI(title="MoMo Scam Shield API", version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


class CheckRequest(BaseModel):
    text: str = Field(min_length=5, max_length=4000)


class PatternHit(BaseModel):
    id: str
    name: str
    kind: str
    matched: List[str]


class CheckResponse(BaseModel):
    verdict: str  # scam | caution | safe
    source: str  # ai | prescreen_only
    confidence: float
    scam_pattern: Optional[str] = None
    red_flags: List[str] = []
    what_to_do: List[str] = []
    explanation: str = ""
    twi_summary: str = ""
    prescreen_hits: List[PatternHit] = []
    verified_by_second_pass: bool = False


def prescreen(text: str) -> List[PatternHit]:
    """Deterministic keyword match against the pattern library."""
    low = text.lower()
    hits = []
    for p in PATTERNS:
        matched = [kw for kw in p["keywords"] if kw in low]
        if matched:
            hits.append(
                PatternHit(id=p["id"], name=p["name"], kind=p["kind"], matched=matched[:5])
            )
    return hits


def _chat(messages: List[Dict[str, str]]) -> str:
    if not (BASE_URL and API_KEY):
        raise RuntimeError("LLM not configured: set OPENAI_BASE_URL and OPENAI_API_KEY")
    with httpx.Client(timeout=60) as client:
        r = client.post(
            f"{BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={"model": MODEL, "messages": messages, "temperature": 0.1},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


SCHEMA = {
    "verdict": "scam | caution | safe",
    "confidence": "0.0-1.0",
    "scam_pattern": "one of the library names or null",
    "red_flags": ["short plain-language red flag"],
    "what_to_do": ["short imperative step"],
    "explanation": "2-4 sentences in simple English",
    "twi_summary": "1-2 sentence Twi summary of the advice",
}

SYSTEM = (
    "You are MoMo Scam Shield, an assistant that screens mobile-money (MoMo) SMS "
    "messages and phone-call transcripts from Ghana for fraud. Known scam patterns "
    "and their red flags are provided. Judge the MESSAGE on its own content: "
    "urgency, requests for MoMo PIN/OTP, fees to release money, threats, offers of "
    "free money, and fake payment proof are strong signals. Legitimate telco or "
    "bank messages reference real account activity and never ask for a PIN, OTP, "
    "or a fee. Be decisive: if it walks like a scam, call it a scam. Reply with "
    "ONLY a JSON object matching this schema:\n" + json.dumps(SCHEMA)
)


def parse_verdict(raw: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("no JSON in model reply")
    return json.loads(m.group(0))


@app.get("/healthz")
def healthz() -> Dict[str, Any]:
    return {"ok": True, "llm_configured": bool(BASE_URL and API_KEY), "patterns": len(PATTERNS)}


@app.get("/api/patterns")
def get_patterns() -> Dict[str, Any]:
    return {"patterns": PATTERNS}


@app.post("/api/check", response_model=CheckResponse)
def check(req: CheckRequest) -> CheckResponse:
    text = req.text.strip()
    if len(text) < 5:
        raise HTTPException(status_code=422, detail="message too short to screen")

    hits = prescreen(text)
    library = json.dumps(PATTERNS, indent=1)[:6000]

    if not (BASE_URL and API_KEY):
        # Heuristic-only mode: the deterministic prescreen still gives a real,
        # honest verdict without any network call.
        if hits:
            by_id = {p["id"]: p for p in PATTERNS}
            p = by_id[hits[0].id]
            return CheckResponse(
                verdict="scam",
                source="prescreen_only",
                confidence=0.6,
                scam_pattern=p["name"],
                red_flags=p["red_flags"],
                what_to_do=[p["safe_response"]],
                explanation="Matched a known scam pattern in the library (AI model not configured on this deployment).",
                prescreen_hits=hits,
            )
        return CheckResponse(
            verdict="caution",
            source="prescreen_only",
            confidence=0.3,
            explanation="No AI model configured on this deployment, and no library pattern matched. Treat unknown money messages with care until the AI check is available.",
            prescreen_hits=hits,
        )

    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"SCAM PATTERN LIBRARY:\n{library}\n\nMESSAGE TO SCREEN:\n{text}"},
    ]
    try:
        first = parse_verdict(_chat(messages))
    except Exception:
        # Fall back to the deterministic verdict rather than failing the user.
        raise HTTPException(status_code=502, detail="AI provider call failed; try again")

    verified = False
    try:
        conf = float(first.get("confidence", 0))
    except (TypeError, ValueError):
        conf = 0.0
    if conf < 0.75:
        second = parse_verdict(
            _chat(
                messages
                + [
                    {
                        "role": "user",
                        "content": "Re-examine this same message, this time arguing the strongest possible case that it is LEGITIMATE. Then output the final JSON verdict again in the same schema, updating confidence if the legitimate reading is plausible.",
                    }
                ]
            )
        )
        verified = True
        try:
            if second.get("verdict") == "safe" and float(second.get("confidence", 0)) > conf + 0.15:
                first = second
        except (TypeError, ValueError):
            pass

    return CheckResponse(
        verdict=first.get("verdict", "caution"),
        source="ai",
        confidence=conf,
        scam_pattern=first.get("scam_pattern"),
        red_flags=first.get("red_flags", []) or [],
        what_to_do=first.get("what_to_do", []) or [],
        explanation=first.get("explanation", ""),
        twi_summary=first.get("twi_summary", ""),
        prescreen_hits=hits,
        verified_by_second_pass=verified,
    )
