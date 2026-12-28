# BriefReady

**Turn ambiguous project requests into structured, evidence-backed briefs without silently inventing what the client never agreed to.**

## Overview

BriefReady is an AI-assisted project brief review and requirements clarification workspace for freelancers and small teams. Users paste a raw client request and receive:

- **Preserved Original Request** with interactive source-to-requirement highlighting.
- **Evidence-Backed Extraction** classified strictly as **Confirmed**, **Unclear**, or **Missing**.
- **Deterministic Quote-Substring Verification** ensuring no fabricated quote reaches the output.
- **Contradiction Detection** flagging conflicting scope, deadlines, budgets, or exclusions.
- **Domain-Aware Client Questions** ranked by risk (`P0`, `P1`, `P2`).
- **Editable Brief & Deliverables Checklist** with explicit `"To be confirmed"` markers for unresolved fields.
- **Export & Diff View** (Markdown, print-friendly PDF, and revision diffing with provenance tracking).

## Repository Structure

```text
briefready/
├── frontend/          # Next.js (App Router), TypeScript, Tailwind CSS, Framer Motion
├── backend/           # FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic
├── docs/              # Detailed architecture, API, testing, and roadmap docs
├── tests/             # Integration, AI evaluation fixtures, and E2E tests
├── .github/           # CI workflows and templates
├── ARCHITECTURE.md    # System architecture, security boundaries, and design decisions
├── .env.example       # Dummy environment variables template
└── .gitignore
```

## Development Status

- **Current Phase**: Phase 2 (Core extraction, Gemini free-tier provider, contradiction detection, domain templates).
- **Target Stack**: Next.js + TypeScript + Tailwind CSS | FastAPI + PostgreSQL (Python 3.11) | Google Gemini API (`google-genai`).

## AI Provider Setup (Free Tier)

1. Obtain a free-tier API key from [Google AI Studio](https://aistudio.google.com/).
2. Set `AI_PROVIDER=gemini`, `AI_MODEL=gemini-2.5-flash-lite` (or your active free-tier model ID), and `AI_API_KEY=...` in `backend/.env`.
3. Never expose `AI_API_KEY` to the frontend or commit `.env`.
