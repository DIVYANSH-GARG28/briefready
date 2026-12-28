from app.schemas.analysis import ClientQuestion, QuestionPriority, RequirementItem

DOMAIN_TEMPLATES: dict[str, list[tuple[str, str, QuestionPriority]]] = {
    "software": [
        ("What authentication or user-role requirements are needed?", "Affects security architecture and effort.", "P0"),
        ("Which third-party integrations or APIs are required?", "External dependencies drive timeline and risk.", "P0"),
        ("Who is responsible for hosting, deployment, and maintenance?", "Clarifies operational ownership.", "P1"),
    ],
    "design": [
        ("Are brand guidelines, logos, or reference designs available?", "Prevents subjective visual rework.", "P1"),
        ("How many revision rounds are included?", "Defines scope boundaries for design delivery.", "P1"),
    ],
    "marketing": [
        ("Who is the target audience and which channels are in scope?", "Determines campaign structure and deliverables.", "P0"),
        ("What budget and success metrics (KPIs) define campaign success?", "Required for media planning and reporting.", "P0"),
    ],
    "writing": [
        ("What is the target word count, tone, and audience?", "Guides editorial direction and effort.", "P1"),
        ("Who is responsible for research, fact-checking, and publishing?", "Clarifies delivery responsibilities.", "P1"),
    ],
    "consulting": [
        ("What specific decisions or deliverables mark engagement completion?", "Establishes clear acceptance criteria.", "P0"),
        ("Which stakeholders must be interviewed or consulted?", "Affects scheduling and dependencies.", "P1"),
    ],
    "events": [
        ("What is the confirmed event date, venue/platform, and expected attendance?", "Blocks logistics and vendor booking.", "P0"),
        ("What is the total event budget and contingency?", "Governs scope of production.", "P0"),
    ],
    "general": [
        ("What are the concrete acceptance criteria for marking this project complete?", "Prevents scope creep at handoff.", "P0"),
        ("What is the target deadline or milestone schedule?", "Required for realistic commitment.", "P0"),
        ("What is the approved budget range?", "Aligns scope with financial constraints.", "P1"),
    ],
}

_PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2}


def enrich_and_rank_questions(
    domain: str,
    existing_questions: list[ClientQuestion],
    requirements: list[RequirementItem],
) -> list[ClientQuestion]:
    """
    Merge AI-proposed questions with domain-aware templates, deduplicate,
    and rank by priority (P0 -> P1 -> P2).
    """
    seen = {q.question.strip().lower() for q in existing_questions}
    merged = list(existing_questions)

    has_unresolved = any(r.classification in ("unclear", "missing") for r in requirements)
    if has_unresolved:
        templates = DOMAIN_TEMPLATES.get(domain.lower(), DOMAIN_TEMPLATES["general"])
        for q_text, why, prio in templates:
            if q_text.strip().lower() not in seen:
                seen.add(q_text.strip().lower())
                merged.append(
                    ClientQuestion(
                        id=f"q-tpl-{len(merged) + 1}",
                        question=q_text,
                        why_it_matters=why,
                        priority=prio,
                    )
                )

    merged.sort(key=lambda q: _PRIORITY_ORDER.get(q.priority, 2))
    return merged
