# Roadmap — BriefReady

## Completed (Phases 0–5)
- Modular monolith (Next.js + FastAPI + Supabase PostgreSQL + Supabase Auth + Google Gemini Free Tier).
- Deterministic Quote-Substring Verifier (Unicode code-point offsets, fail-closed).
- Domain-Aware Question Templates (`P0`/`P1`/`P2`).
- Contradiction Detection & Scope Exclusion preservation.
- Editable Brief, Deliverables Checklist, Markdown/Print-PDF Export, and Persisted Revision Diff.
- Editorial Landing Page (`/`) with deterministic interactive preview + Document Intelligence Workspace (`/workspace`).

## Future Improvements
1. Redis-backed distributed rate limiting and idempotency for multi-instance scaling.
2. Automated Playwright E2E suite in CI.
3. Server-side PDF rendering option alongside browser Print-to-PDF.
