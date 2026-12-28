import re
from app.schemas.analysis import ContradictionFlag, RequirementItem

_NUMBER_RE = re.compile(r"\b(\d+)\s*(pages?|screens?|weeks?|days?|months?)\b", re.IGNORECASE)


def detect_contradictions(requirements: list[RequirementItem]) -> list[ContradictionFlag]:
    """
    Deterministic contradiction detector.
    Preserves both conflicting statements and their evidence without silently choosing one side.
    """
    flags: list[ContradictionFlag] = []
    seen_pairs: set[tuple[str, str]] = set()

    # 1. Numeric unit conflicts (e.g. "5 pages" vs "3 pages", "2 weeks" vs "4 weeks")
    unit_mentions: dict[str, list[tuple[RequirementItem, int, str]]] = {}
    for req in requirements:
        if req.classification == "missing":
            continue
        text = " ".join(s.exact_quote for s in req.evidence) or req.description
        for match in _NUMBER_RE.finditer(text):
            num = int(match.group(1))
            unit = match.group(2).lower().rstrip("s")
            unit_mentions.setdefault(unit, []).append((req, num, match.group(0)))

    for unit, items in unit_mentions.items():
        if len(items) < 2:
            continue
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                req_a, num_a, phrase_a = items[i]
                req_b, num_b, phrase_b = items[j]
                if req_a.id != req_b.id and num_a != num_b:
                    pair = tuple(sorted((req_a.id, req_b.id)))
                    if pair not in seen_pairs:
                        seen_pairs.add(pair)
                        flags.append(
                            ContradictionFlag(
                                id=f"contra-{len(flags) + 1}",
                                requirement_a_id=req_a.id,
                                requirement_b_id=req_b.id,
                                summary=f"Conflicting {unit} counts: '{phrase_a}' vs '{phrase_b}'.",
                                quote_a=req_a.evidence[0].exact_quote if req_a.evidence else req_a.description,
                                quote_b=req_b.evidence[0].exact_quote if req_b.evidence else req_b.description,
                            )
                        )

    return flags
