# MoMo Scam Shield - ForgeHacks December 2026 build plan

Event window: Sat Dec 20 - Sun Dec 27, 2026. Deadline: Sun Dec 27, 12:00 PM EST
(5:00 PM Accra). Solo entry. Judging weighs real-world impact, technical AI
depth, innovation, execution, and presentation equally.

## Done already (Sun Dec 20)
- [x] Repo scaffold: FastAPI agent, pattern library (10 documented patterns), web UI
- [x] Two-stage pipeline: deterministic pre-screen + LLM verdict, verify pass on low confidence
- [x] Honest offline mode (pre-screen works with zero AI configured)

## Mon Dec 21 - deploy day
- [ ] Backend live on Hugging Face Spaces (free) or Render free; secrets set
- [ ] Wire web/config.js to the live API, GitHub Pages live
- [ ] End-to-end test on a real phone browser

## Tue Dec 22 - harden the agent
- [ ] Grow the library from real reporting (banks/telco fraud advisories); target 15+ patterns
- [ ] Confidence calibration + the verify pass proven on edge cases
- [ ] Basic rate limiting + input length guard

## Wed Dec 23 - presentation
- [ ] Demo script: 3 sample messages, paste, verdict, red flags, Twi line
- [ ] Screenshots, GIF or screen capture for the Devpost gallery
- [ ] README polish, architecture diagram

## Thu Dec 24 - video
- [ ] Record the 2-3 minute technical walkthrough (problem, architecture, demo, limits)

## Fri Dec 25 - Christmas, rest / buffer

## Sat Dec 26 - submit
- [ ] Fill the Devpost submission form (about, built-with, gallery, video, GitHub)
- [ ] Submit early, then final QA

## Sun Dec 27 - deadline day (5 PM Accra)
- [ ] Only fixes if anything broke; everything submitted before this day
