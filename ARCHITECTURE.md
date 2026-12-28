# BriefReady — Architecture & Engineering Decisions

## 1. Architectural Style
BriefReady is built as a **modular monolith** to maximize reliability, transactional integrity, and velocity without unnecessary distributed-systems overhead.

- **Frontend**: Next.js (App Router), TypeScript, Tailwind CSS, Framer Motion.
- **Backend**: Python 3.14.6, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PostgreSQL (`psycopg[binary]`).
- **AI Layer**: Provider-abstracted, server-side only, structured-output extraction with bounded retries and strict prompt-injection isolation.

## 2. Core Separation: AI Interpretation vs. Deterministic Validation
The LLM proposes classifications, interpretations, and supporting quotations. It **never** has authority to bypass domain invariants.

The deterministic `domain/` layer (zero LLM SDK imports) enforces:
1. **Valid Evidence**: Every `Confirmed` and `Unclear` item must resolve to an exact span in the immutable original source.
2. **Valid Schemas**: Strict Pydantic validation of all categories, classifications, and priorities.
3. **Classification Invariants**: `Missing` items cannot carry fabricated quotes; unresolved fields must remain `"To be confirmed"`.
4. **Contradiction Flags**: Conflicting statements (scope, deadlines, budgets, exclusions) are flagged rather than silently resolved.
5. **Provenance Preservation**: Every brief item tracks whether it is `ai_generated`, `user_edited`, or `user_approved`.

## 3. Evidence Verification Redesign (Improvement 1)
LLM-generated character offsets are **never** trusted directly.
1. The LLM returns exact supporting quotations and contextual anchors.
2. The backend resolves each quotation against the **immutable original source**.
3. The backend computes canonical **Unicode code-point offsets** (`start_offset`, `end_offset`).
4. The backend verifies `0 <= start_offset < end_offset <= len(source)` and exact substring equality.
5. **Ambiguous duplicate matches** are flagged for review rather than silently resolved.
6. **Invalid evidence fails closed** (rejected/downgraded; never presented as confirmed).
7. The frontend converts canonical Unicode code-point offsets to JavaScript UTF-16 indices (`Array.from(text)` / code-point mapping) so highlighting remains accurate for emojis and non-BMP characters.

## 4. Authentication & Multi-Tenancy
- **Recommended Managed Provider**: **Clerk** (or Supabase Auth) for rapid, standards-compliant auth without custom password storage.
- **JWT Verification**: Backend verifies JWT signatures via JWKS, validating `iss`, `aud`, `exp`, and `sub` on every protected request. Browser-supplied user IDs are never trusted.
- **Session & Logout**: Short-lived access tokens with managed refresh; logout clears client session state and revokes refresh sessions via provider.
- **Guest Mode**: Stateless by default. Raw client text is not persisted in the database or application logs.
- **Guest-to-Account Migration**: When a guest signs in, their current in-memory/session analysis can be explicitly saved to their personal workspace via `POST /api/v1/briefs`.
- **Workspace Ownership**: Every saved brief, analysis, and revision is scoped to `workspace_id` and `created_by`. Server-side ownership checks are enforced on every query and mutation.

## 5. Logging, Privacy & Reliability
- **No Raw Content in Logs**: Application logs record `request_id`, `status_code`, `latency_ms`, and `token_usage`—never raw client briefs.
- **Explicit Status & Failure Handling**: Analyses expose explicit states (`pending`, `processing`, `completed`, `failed`) with recoverable error responses.
- **Idempotency**: Brief creation and revision saves support idempotency keys to prevent duplicate writes.
