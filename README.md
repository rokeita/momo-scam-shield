# 🛡️ MoMo Scam Shield

An AI screening agent for Ghana mobile-money (MoMo) fraud. Paste a suspicious SMS
or a phone-call transcript and get a verdict, the red flags in plain language,
what to do next, and a Twi summary. ForgeHacks December 2026 entry.

## Why

MoMo fraud is Ghana's most common digital crime: fake prize promos, "wrong send"
flips, reversal-agent fees, SIM-block threats, courier fees, double-your-money
flips. The advice is always the same and always arrives too late. Scam Shield
puts a screening agent where the message actually lands: paste, verdict, done.

## How it works

```
 SMS / call transcript
        |
        v
 [1] Deterministic pre-screen -- keyword match against the scam-pattern
     library (data/patterns.json). Free, instant, works with no network.
        |
        v
 [2] AI verdict -- LLM classifies against the library with a strict JSON
     schema: verdict (scam / caution / safe), confidence, red flags,
     what-to-do steps, plain-English explanation, Twi summary.
        |
        v
 [3] Verify pass -- when confidence < 0.75, a second pass argues the
     strongest case that the message is LEGITIMATE, then the two verdicts
     are reconciled. One-sided guesses get caught.
        |
        v
 Verdict card: badge, pattern name, red flags, what to do, Twi line.
```

The web app degrades honestly: with no API connected it runs the library
pre-screen in the browser and says so; with the API connected it shows the AI
verdict and whether the second pass ran.

## Repo layout

- `api/` FastAPI backend (`/api/check`, `/api/patterns`, `/healthz`), Dockerfile for Hugging Face Spaces
- `data/patterns.json` seeded library of 10 documented Ghana MoMo scam patterns
- `web/` single-page frontend (GitHub Pages ready)

## Quickstart

```bash
pip install -r api/requirements.txt
OPENAI_BASE_URL=https://your-provider/v1 OPENAI_API_KEY=... SCAM_MODEL=... \
  uvicorn api.main:app --host 0.0.0.0 --port 7860
# frontend: open web/index.html (set window.SCAM_API_BASE in web/config.js)
```

Without `OPENAI_*` env vars the API still runs and returns honest pre-screen
verdicts (`"source": "prescreen_only"`), so the demo never hard-fails.

## Honesty note (hackathon rules)

Pre-existing before ForgeHacks December 2026: the author's experience from
[scamcheck-ghana](https://github.com/rokeita/scamcheck-ghana) (a WhatsApp scam-
number checker) informed the domain knowledge, but no code or project from it
is reused or resubmitted here. Everything in this repo was built during the
ForgeHacks December 2026 event window (Dec 20-27, 2026).

## Status

Scaffold + core agent complete (Dec 20). Build plan in [PLAN.md](PLAN.md).

Educational tool. Not legal or financial advice. Never share your MoMo PIN.
