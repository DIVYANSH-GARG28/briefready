from dataclasses import dataclass
from app.schemas.analysis import EvidenceSpan


@dataclass(frozen=True)
class VerificationResult:
    is_valid: bool
    spans: list[EvidenceSpan]
    validation_status: str  # "verified" | "ambiguous" | "rejected"


def resolve_quote_to_spans(source_text: str, quote: str, source_id: str = "primary") -> VerificationResult:
    """
    Resolve an LLM-proposed quotation against the immutable original source_text.
    Uses Python's native Unicode code-point indexing.
    - Fails closed if quote is empty or not found verbatim.
    - Flags ambiguous duplicate matches rather than silently picking one.
    """
    if not quote or not quote.strip():
        return VerificationResult(is_valid=False, spans=[], validation_status="rejected")

    matches: list[tuple[int, int]] = []
    start = 0
    while True:
        idx = source_text.find(quote, start)
        if idx == -1:
            break
        end = idx + len(quote)
        # Verify exact substring invariant
        if 0 <= idx < end <= len(source_text) and source_text[idx:end] == quote:
            matches.append((idx, end))
        start = idx + 1

    if not matches:
        return VerificationResult(is_valid=False, spans=[], validation_status="rejected")

    is_ambiguous = len(matches) > 1
    spans = [
        EvidenceSpan(
            source_id=source_id,
            start_offset=s,
            end_offset=e,
            exact_quote=quote,
            is_ambiguous=is_ambiguous,
            match_count=len(matches),
        )
        for s, e in matches
    ]
    return VerificationResult(
        is_valid=True,
        spans=spans,
        validation_status="ambiguous" if is_ambiguous else "verified",
    )
