# BriefReady — 3-Minute Demo Script & Judge Q&A

## 3-Minute Live Demo Flow
1. **Landing Page (`/`)**: Show the problem ("Turn vague project requests into clear, reviewable briefs") and click through the deterministic hero preview.
2. **Workspace (`/workspace`)**: Click **Load Example Request** -> **Analyze Request**.
3. **Evidence Spotlight**: Click a Confirmed requirement (`five-page marketing website`) to highlight the exact span in the preserved source text.
4. **Ambiguity & Exclusions**: Show `modern` / `quickly` flagged as Unclear and `No mobile app` preserved as an explicit exclusion.
5. **Questions & Editing**: Show `P0`/`P1` client questions, edit a description (`user_edited`), and click **Approve Requirement** (`user_approved`).
6. **Persistence & Export**: Save Brief (authenticated), show Revision Diff, and export via **Copy Brief** / **.md** / **Print / PDF**.

## 10 Difficult Judge Questions
1. **Why not just use ChatGPT?** ChatGPT mixes assumptions with facts and has no deterministic quote-substring verification or `"To be confirmed"` lock.
2. **How is hallucination risk reduced?** Every `Confirmed` or `Unclear` item must pass `verifier.py` against the immutable source text; invalid quotes fail closed.
3. **What does deterministic verification actually guarantee?** It proves the cited words exist verbatim in the source; semantic interpretation is reviewed by the human user.
4. **How are exclusions handled?** Explicitly excluded items (`is_excluded=True`) are preserved and separated from confirmed deliverables.
5. **How are contradictions handled?** `contradictions.py` flags conflicting statements (e.g., `5 pages` vs `3 pages`) and preserves both quotes without silently choosing one.
6. **What happens when evidence is invalid?** It fails closed (`validation_status="rejected"`) and is downgraded to `unclear`—never `confirmed`.
7. **How do you protect client information?** Guest mode is stateless; raw briefs are never logged; authenticated briefs are workspace-isolated with server-side JWT verification.
8. **Why use a modular monolith?** Transactional integrity for brief + revision writes and rapid iteration without distributed-systems overhead.
9. **How do revisions remain consistent?** Optimistic concurrency (`expected_version` -> `409 Conflict`) + atomic `BriefRevision` creation in one DB transaction.
10. **What are the current limitations?** Single-instance in-memory rate limiting/idempotency and no automated Playwright E2E in CI yet.
