import pytest

from app.ai.base import RawExtractedItem, RawExtractionPayload
from app.core.config import Settings
from app.domain.classifier import enforce_classification_rules
from app.domain.exporter import export_brief_markdown
from app.services.analysis_service import process_analysis


def item(quote, title="Requirement", classification="confirmed"):
    return RawExtractedItem(
        title=title, description=quote, category="features",
        classification=classification, supporting_quotes=[quote],
        is_optional=False, is_excluded=False,
    )


@pytest.mark.parametrize(("source", "quote", "expected"), [
    ("The launch date is undecided.", "launch date", "unclear"),
    ("We have not finalized the launch date.", "launch date", "unclear"),
    ("The mobile app is excluded.", "mobile app", "excluded"),
    ("Mobile app is excluded from this phase.", "Mobile app", "excluded"),
    ("Mobile support might be needed later.", "Mobile support", "unclear"),
    ("Build a responsive web application.", "responsive web application", "confirmed"),
    ("We may add payment integration later.", "payment integration", "unclear"),
    ("The launch date is tentatively June 5.", "June 5", "unclear"),
    ("If funding is approved, build a mobile app.", "build a mobile app", "unclear"),
    ("Build a web app and payment support may be needed later.", "Build a web app", "confirmed"),
    ("Build a web app and payment support may be needed later.", "payment support", "unclear"),
    ("Build a web app and the mobile app is excluded.", "the mobile app", "excluded"),
    ("The mobile app is not excluded.", "mobile app", "unclear"),
])
def test_source_qualifiers_override_provider(source, quote, expected):
    result = enforce_classification_rules("req-1", item(quote), source)
    assert result.classification == expected
    assert result.validation_status == "verified"
    assert all(source[s.start_offset:s.end_offset] == s.exact_quote for s in result.evidence)


def test_original_case_through_analysis_and_export(monkeypatch):
    source = "The launch date is undecided.\nThe mobile app is excluded."
    class Provider:
        def extract(self, source_text):
            return RawExtractionPayload(domain="software", questions=[], requirements=[
                item("The launch date is undecided.", "Launch date"),
                item("The mobile app is excluded.", "Mobile app"),
            ])
    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda _: Provider())
    result = process_analysis(source, Settings())
    assert [r.classification for r in result.requirements] == ["unclear", "excluded"]
    for req, original in zip(result.requirements, source.splitlines()):
        assert req.evidence[0].exact_quote == original
        assert source[req.evidence[0].start_offset:req.evidence[0].end_offset] == original
    markdown = export_brief_markdown(result)
    confirmed = markdown.split("## Confirmed Requirements")[1].split("## Unclear")[0]
    assert "Launch date" not in confirmed and "Mobile app" not in confirmed
    assert "## Scope Exclusions" in markdown


def test_mixed_quote_and_invalid_evidence_fail_closed():
    source = "Build a web app, but the mobile app is excluded."
    assert enforce_classification_rules("r", item(source), source).classification == "unclear"
    result = enforce_classification_rules("r", item("Build a desktop app"), source)
    assert result.classification == "unclear"
    assert result.validation_status == "rejected"


def test_conflicting_statements_preserved_for_clarification(monkeypatch):
    source = "We need 5 pages for the site. Actually keep it to 3 pages max."
    class Provider:
        def extract(self, source_text):
            return RawExtractionPayload(domain="software", questions=[], requirements=[
                item("5 pages", "Initial page count"),
                item("3 pages", "Maximum page count"),
            ])
    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda _: Provider())
    result = process_analysis(source, Settings())
    assert [r.classification for r in result.requirements] == ["unclear", "unclear"]
    assert [(f.quote_a, f.quote_b) for f in result.contradictions] == [("5 pages", "3 pages")]
    assert [r.evidence[0].exact_quote for r in result.requirements] == ["5 pages", "3 pages"]
