import pytest

from app.ai.base import RawExtractedItem
from app.domain.classifier import enforce_classification_rules


@pytest.mark.parametrize(("source", "expected"), [
    ("The launch date is provisional.", "unclear"),
    ("Our provisional launch date is 15 March.", "unclear"),
    ("The launch date is confirmed as 15 March.", "confirmed"),
    ("The launch date is final.", "confirmed"),
    ("The launch date is undecided.", "unclear"),
    ("We may launch in March.", "unclear"),
    ("The mobile app is excluded.", "excluded"),
])
def test_source_language_overrides_provider_confirmation(source, expected):
    item = RawExtractedItem(
        title="Source statement",
        description=source,
        category="timeline",
        classification="confirmed",
        supporting_quotes=[source],
        is_optional=False,
        is_excluded=False,
    )
    result = enforce_classification_rules("req-1", item, source)
    assert result.classification == expected
    assert result.validation_status == "verified"
    assert len(result.evidence) == 1
    span = result.evidence[0]
    assert span.exact_quote == source
    assert source[span.start_offset:span.end_offset] == source
