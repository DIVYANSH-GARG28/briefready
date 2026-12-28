# BriefReady

**Turn ambiguous project requests into structured, evidence-backed briefs without silently inventing what the client never agreed to.**

[![Live App](https://img.shields.io/badge/Live%20App-Vercel-000000?style=flat-square&logo=vercel)](https://briefready-puce-three.vercel.app/)
[![Backend API](https://img.shields.io/badge/API-Render-46E3B7?style=flat-square&logo=render)](https://briefready-api-zh2y.onrender.com/health)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](backend/requirements.in)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?style=flat-square&logo=next.js)](frontend/package.json)

---

## Live Deployment

- **Frontend (Vercel)**: [https://briefready-puce-three.vercel.app/](https://briefready-puce-three.vercel.app/)
- **Backend API (Render)**: [https://briefready-api-zh2y.onrender.com/health](https://briefready-api-zh2y.onrender.com/health)

> **Note**: The Render free-tier backend spins down after inactivity; the landing page automatically pings `/health` on load to warm it up.

---

## Product Screenshots

### Editorial Landing Page & Deterministic Preview
![BriefReady Landing Page](docs/presentation/evidence/vercel_landing.png)

### Document Intelligence Workspace (`Source → Analysis → Brief`)
![BriefReady Workspace](docs/presentation/evidence/vercel_workspace.png)

---

## Core Differentiator

**AI proposes interpretations. Deterministic backend validation enforces the rules. Humans approve scope.**

Generic AI tools silently invent page counts, timelines, and tech stacks. BriefReady never trusts raw LLM offsets or unverified claims:
1. **Deterministic Quote-Substring Verifier**: Every `Confirmed` or `Unclear` item must resolve verbatim against the immutable `source_text` using canonical **Unicode code-point offsets** (accurately handling emojis and non-BMP characters). Ambiguous duplicate matches are flagged; invalid quotes **fail closed**.
2. **Domain-Aware Question Templates**: Configurable templates across `software`, `design`, `marketing`, `writing`, `consulting`, `events`, and `general`, deduplicated and ranked `P0` / `P1` / `P2`.
3. **Export & Persisted Revision Diff**: Markdown (`.md`) download, Copy Brief, Copy Questions, clean Print-to-PDF (`@media print`), and persisted `BriefRevision` snapshot comparison with `ai_generated`, `user_edited`, and `user_approved` provenance.

---

## Architecture

```mermaid
flowchart LR
    A[Client Request] --> B[FastAPI /api/v1/analyses]
    B --> C[Google Gemini API\ngemini-3.5-flash-lite]
    C --> D[Deterministic Verifier\nUnicode Code-Point Offsets]
    D --> E[Classifier & Contradiction\nDetector]
    E --> F[Domain Question\nTemplates P0/P1/P2]
    F --> G[Next.js Workspace\nBrief, Checklist, Diff, Export]
    G <--> H[(Supabase PostgreSQL\n& Supabase Auth JWKS)]
```

---

## Repository Structure

```text
briefready/
├── frontend/                  # Next.js 16 (App Router), TypeScript, Tailwind CSS, Framer Motion
├── backend/                   # FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, psycopg
│   ├── app/
│   │   ├── ai/                # Provider-neutral interface + GeminiProvider (google-genai)
│   │   ├── api/v1/            # Versioned REST endpoints (/analyses, /briefs, /revisions)
│   │   ├── auth/              # Supabase JWT JWKS verification & workspace membership
│   │   ├── core/              # Config, structured logging, security headers, rate limit, idempotency
│   │   ├── db/                # SQLAlchemy 2.x models & session management
│   │   ├── domain/            # Deterministic verifier, classifier, contradictions, templates, exporter
│   │   └── services/          # Analysis & brief lifecycle orchestration
│   └── tests/                 # 69 pytest tests (verifier, security/IDOR, persistence, 15-brief eval)
├── docs/                      # DEMO_AND_QA.md, ROADMAP.md, TESTING.md, presentation & evidence
├── ARCHITECTURE.md
├── SECURITY.md
└── .env.example
```

---

## Local Setup

### 1. Backend (`backend/`)
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.lock.txt
copy ..\.env.example .env
# Add DATABASE_URL, AI_API_KEY (Google AI Studio), SUPABASE_JWT_ISSUER, SUPABASE_JWKS_URL
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 2. Frontend (`frontend/`)
```powershell
cd frontend
npm install
# Create .env.local with NEXT_PUBLIC_API_BASE_URL, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
npm run dev
```

---

## Testing & Verification

- **Backend (`69 passed, 0 failed`)**:
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend Production Build (`0` errors)**:
  ```powershell
  cd frontend
  npm run build
  ```

---

## Known Limitations

- In-memory rate limiting and idempotency are single-instance only (Redis planned for multi-instance production).
- Render free-tier backend experiences cold starts after 15 minutes of inactivity.
- Google Gemini free-tier requests are subject to Google AI Studio RPM/RPD quotas.
- Automated Playwright browser E2E tests are not yet wired into CI.
