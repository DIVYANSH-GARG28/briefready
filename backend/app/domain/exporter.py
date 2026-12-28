from app.schemas.analysis import AnalysisResponse


def export_brief_markdown(analysis: AnalysisResponse) -> str:
    """
    Export structured brief to Markdown, preserving status labels,
    unresolved 'To be confirmed' markers, and provenance.
    """
    lines = [
        f"# Project Brief ({analysis.domain})",
        "",
        "## Confirmed Requirements",
    ]
    confirmed = [r for r in analysis.requirements if r.classification == "confirmed"]
    if confirmed:
        for r in confirmed:
            lines.append(f"- **{r.title}** (`{r.provenance}`): {r.description}")
    else:
        lines.append("- *To be confirmed*")

    lines.extend(["", "## Unclear / Pending Clarification"])
    unclear = [r for r in analysis.requirements if r.classification == "unclear"]
    if unclear:
        for r in unclear:
            lines.append(f"- **{r.title}** (`{r.provenance}`): {r.description} — *To be confirmed*")
    else:
        lines.append("- None")

    lines.extend(["", "## Missing Information"])
    missing = [r for r in analysis.requirements if r.classification == "missing"]
    if missing:
        for r in missing:
            lines.append(f"- **{r.title}**: *To be confirmed* (No supporting phrase — not stated in the original request)")
    else:
        lines.append("- None")

    lines.extend(["", "## Scope Exclusions"])
    excluded = [r for r in analysis.requirements if r.classification == "excluded"]
    for r in excluded:
        lines.append(f"- **{r.title}** (`{r.provenance}`): {r.description}")
    if not excluded:
        lines.append("- None")

    lines.extend(["", "## Prioritised Client Questions"])
    for q in analysis.questions:
        lines.append(f"- **[{q.priority}]** {q.question} — *{q.why_it_matters}*")

    return "\n".join(lines)
