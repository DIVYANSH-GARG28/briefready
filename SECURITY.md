# Security Policy & Threat Model — BriefReady

## 1. Trust Boundaries
- **Browser (Untrusted)**: Holds only `NEXT_PUBLIC_SUPABASE_ANON_KEY` (publishable key) and user session JWT. Never holds `DATABASE_URL`, `AI_API_KEY`, or Supabase service-role keys.
- **FastAPI Backend (Trusted Boundary)**: Validates Supabase JWTs via JWKS (`RS256`/`ES256`, `iss`, `aud`, `exp`, `sub`), enforces workspace membership server-side, and runs deterministic evidence verification.
- **External Services**: Google Gemini API (receives untrusted client request data wrapped as `PROJECT_REQUEST_DATA`), Supabase PostgreSQL (parameterised SQLAlchemy 2.x queries).

## 2. Security Controls Implemented
- **Authentication & Authorization**: `verify_supabase_jwt` rejects missing/malformed/expired tokens (`401`). `verify_workspace_membership` enforces workspace isolation (`403`) on every brief and revision endpoint.
- **Prompt-Injection Defence**: Client text is treated strictly as untrusted data; structured JSON schema is enforced; deterministic `verifier.py` fails closed on any quote not found verbatim in `source_text`.
- **Logging & Privacy**: Structured JSON logging records `request_id`, `status_code`, and `latency_ms`—never raw client briefs, tokens, or API keys. Guest analyses are stateless and not persisted.
- **HTTP Hardening**: Strict CORS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store`, and `15,000` char payload limit.

## 3. Known Limitations
- In-memory rate limiting and idempotency stores are single-instance only (Redis required for multi-instance production).
- No external third-party security audit has been performed.
