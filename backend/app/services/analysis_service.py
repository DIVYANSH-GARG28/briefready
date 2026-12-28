import hashlib
import uuid
from app.ai.base import RawExtractionPayload
from app.ai.provider import get_extraction_provider
from app.core.config import Settings
from app.domain.classifier import enforce_classification_rules
from app.domain.contradictions import detect_contradictions
from app.domain.templates import enrich_and_rank_questions
from app.schemas.analysis import AnalysisResponse, ClientQuestion


def process_analysis(
    source_text: str,
    settings: Settings,
    is_guest: bool = True,
) -> AnalysisResponse:
    analysis_id = str(uuid.uuid4())
    source_hash = hashlib.sha256(source_text.encode("utf-8")).hexdigest()

    provider = get_extraction_provider(settings)
    raw: RawExtractionPayload = provider.extract(source_text)

    verified_requirements = []
    title_to_id: dict[str, str] = {}

    for idx, item in enumerate(raw.requirements):
        req_id = f"req-{idx + 1}"
        title_to_id[item.title] = req_id
        verified_requirements.append(enforce_classification_rules(req_id, item, source_text))

    contradictions = detect_contradictions(verified_requirements)
    conflicting_ids = {
        req_id for flag in contradictions
        for req_id in (flag.requirement_a_id, flag.requirement_b_id)
    }
    for requirement in verified_requirements:
        if requirement.id in conflicting_ids and requirement.classification == "confirmed":
            requirement.classification = "unclear"
            requirement.notes = "Conflicting source statements require clarification."

    raw_questions = [
        ClientQuestion(
            id=f"q-{idx + 1}",
            question=q.question,
            why_it_matters=q.why_it_matters,
            priority=q.priority,
            linked_requirement_id=title_to_id.get(q.linked_title or ""),
        )
        for idx, q in enumerate(raw.questions)
    ]
    questions = enrich_and_rank_questions(raw.domain, raw_questions, verified_requirements)

    return AnalysisResponse(
        analysis_id=analysis_id,
        processing_status="completed",
        domain=raw.domain,
        source_hash=source_hash,
        source_text=source_text,
        requirements=verified_requirements,
        questions=questions,
        contradictions=contradictions,
        is_guest=is_guest,
    )
