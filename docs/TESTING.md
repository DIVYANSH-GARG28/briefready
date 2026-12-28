# Testing & Evaluation — BriefReady

## 1. Backend Test Suite
Run from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Covers:
- Evidence verifier (`test_verifier.py`): Unicode code-point offsets, emojis/non-BMP, ambiguous duplicates, fail-closed on fabricated quotes.
- Security & Auth (`test_audit_security_and_verifier.py`, `test_phase3b_persistence.py`): `401` on invalid/expired/missing JWTs, `403` cross-user/cross-workspace isolation, `409` optimistic concurrency.
- Gemini Provider (`test_gemini_provider.py`): Structured output parsing, `429` quota handling, timeouts, malformed JSON.
- Domain & Idempotency (`test_phase2_domain.py`, `test_phase3_first.py`): Optional/exclusion rules, contradictions, domain templates, rate limiting, concurrent idempotency.
- 15-Brief Synthetic Evaluation Corpus (`test_eval_corpus.py`): 15 synthetic scenarios + contradiction/invalid-evidence invariants.

## 2. Frontend Production Build
Run from `frontend/`:
```powershell
npm run build
```

## 3. Known Gaps
- Automated Playwright browser E2E suite is not yet wired; browser flows were verified via production build and API integration.
