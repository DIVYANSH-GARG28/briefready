import re

from app.ai.base import RawExtractedItem
from app.domain.verifier import resolve_quote_to_spans
from app.schemas.analysis import RequirementItem

# Inspect the complete local clause, since a quote may omit its qualifier.
_BOUNDARY = re.compile(r"[.!?;\n]|\s+(?:and|but|while)\s+|,\s*")
_UNCERTAIN = re.compile(
    r"\b(?:undecided|unconfirmed|unresolved|unclear|unknown|tentative|tentatively|provisional|"
    r"possibly|possible|perhaps|maybe|may|might|could|would|optional|later|"
    r"if|unless|depending|subject to|proposed|considering|"
    r"not (?:yet |been |yet been )?(?:finali[sz]ed|decided|confirmed|agreed|set|determined)|"
    r"to be (?:decided|determined|confirmed)|no (?:confirmed |final )?(?:date|deadline)|tbd|tbc)\b", re.I
)
_EXCLUDED = re.compile(
    r"\b(?:excluded|excludes|excluding|out of scope|outside (?:the )?scope|"
    r"not (?:included|in scope|part of (?:the )?scope)|"
    r"will not (?:include|build|support|provide)|"
    r"no (?!more\b|less\b|later\b|earlier\b|than\b)\w+)", re.I
)
_NEGATED_EXCLUSION = re.compile(r"\b(?:not|never|not yet)\s+(?:excluded|excluding|out of scope)\b", re.I)
_AFFIRMATIVE = re.compile(
    r"\b(?:build|create|include|includes|must|shall|will|require|requires|required|"
    r"need|needs|deliver|provide|support|supports|has|have|is|are|use|implement)\b", re.I
)
_NEGATION = re.compile(r"\b(?:not|never|cannot|can't|won't|without|neither)\b", re.I)


def _local_context(source: str, start: int, end: int) -> tuple[str, bool]:
    while end > start and source[end - 1] in ".!?;\n ":
        end -= 1
    boundaries = list(_BOUNDARY.finditer(source))
    left = max((m.end() for m in boundaries if m.end() <= start), default=0)
    right = min((m.start() for m in boundaries if m.start() >= end), default=len(source))
    crosses_boundary = any(start < m.start() and m.end() < end for m in boundaries)
    return source[left:right], crosses_boundary


def enforce_classification_rules(
    req_id: str, item: RawExtractedItem, source_text: str
) -> RequirementItem:
    common = dict(id=req_id, title=item.title, description=item.description,
                  category=item.category, provenance="ai_generated")
    if item.classification == "missing" and not item.supporting_quotes:
        return RequirementItem(**common, classification="missing",
                               evidence=[], validation_status="missing_no_quote")

    spans = []
    ambiguous = False
    for quote in item.supporting_quotes:
        result = resolve_quote_to_spans(source_text, quote)
        if not result.is_valid:
            return RequirementItem(**common, classification="unclear", evidence=[],
                                   validation_status="rejected",
                                   notes="Evidence quote failed deterministic substring verification.")
        spans.extend(result.spans)
        ambiguous |= result.validation_status == "ambiguous"
    if not spans:
        return RequirementItem(**common, classification="unclear", evidence=[],
                               validation_status="rejected",
                               notes="Evidence quote failed deterministic substring verification.")

    contexts = [_local_context(source_text, s.start_offset, s.end_offset) for s in spans]
    clauses = [context for context, _ in contexts]
    mixed = any(crosses for _, crosses in contexts)
    uncertain = any(_UNCERTAIN.search(c) or _NEGATED_EXCLUSION.search(c) for c in clauses)
    # A condition before a comma can qualify the following clause.
    for span in spans:
        left = max((m.end() for m in re.finditer(r"[.!?;\n]", source_text[:span.start_offset])), default=0)
        right_match = re.search(r"[.!?;\n]", source_text[span.end_offset:])
        right = span.end_offset + right_match.start() if right_match else len(source_text)
        uncertain |= bool(re.search(r"\b(?:if|unless|depending on|subject to)\b",
                                    source_text[left:right], re.I))
    excluded = [bool(_EXCLUDED.search(c)) for c in clauses]
    classification = item.classification
    notes = None
    if ambiguous or mixed or uncertain or item.is_optional:
        classification = "unclear"
        notes = "Optional item or unresolved or ambiguous source statement."
    elif all(excluded):
        classification = "excluded"
        notes = "Explicitly excluded from scope."
    elif any(excluded) or item.is_excluded or classification == "excluded":
        classification = "unclear"
        notes = "Scope exclusion requires clarification."
    elif any(_NEGATION.search(c) for c in clauses):
        classification = "unclear"
        notes = "Negated statement requires clarification."
    elif classification == "confirmed" and not all(_AFFIRMATIVE.search(c) for c in clauses):
        classification = "unclear"
        notes = "An explicit affirmative commitment was not established."
    elif classification == "missing":
        classification = "unclear"
    return RequirementItem(**common, classification=classification, evidence=spans,
                           validation_status="ambiguous" if ambiguous else "verified", notes=notes)
