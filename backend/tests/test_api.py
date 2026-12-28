import logging
from fastapi.testclient import TestClient
from app.ai.base import RawExtractedItem, RawExtractionPayload, RawQuestionItem
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert "X-Request-ID" in res.headers
    assert res.headers["X-Content-Type-Options"] == "nosniff"


def test_briefs_requires_authentication():
    res = client.get("/api/v1/briefs")
    assert res.status_code == 401


def test_guest_analysis_vertical_slice_and_no_raw_text_in_logs(monkeypatch, caplog):
    sample_text = "Build a 🚀 five-page website quickly. Keep it modern."
    fake_payload = RawExtractionPayload(
        domain="website_development",
        requirements=[
            RawExtractedItem(
                title="Five-page website",
                description="Build a website with five pages.",
                category="deliverables",
                classification="confirmed",
                supporting_quotes=["five-page website"],
                is_optional=False,
                is_excluded=False,
            ),
            RawExtractedItem(
                title="Modern design & quick timeline",
                description="Subjective visual style and timeline.",
                category="constraints",
                classification="unclear",
                supporting_quotes=["quickly", "modern"],
                is_optional=False,
                is_excluded=False,
            ),
            RawExtractedItem(
                title="Hosting responsibility",
                description="Not stated in the original request.",
                category="responsibilities",
                classification="missing",
                supporting_quotes=[],
                is_optional=False,
                is_excluded=False,
            ),
        ],
        questions=[
            RawQuestionItem(
                question="What target launch date does 'quickly' mean?",
                why_it_matters="Required to commit to a delivery schedule.",
                priority="P0",
                linked_title="Modern design & quick timeline",
            )
        ],
    )

    class _FakeProvider:
        def extract(self, source_text: str):
            return fake_payload

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda settings: _FakeProvider())

    with caplog.at_level(logging.INFO):
        res = client.post("/api/v1/analyses", json={"source_text": sample_text})

    assert res.status_code == 200
    data = res.json()
    assert data["processing_status"] == "completed"
    assert data["is_guest"] is True
    assert len(data["requirements"]) == 3
    assert data["requirements"][0]["classification"] == "confirmed"
    assert data["requirements"][0]["validation_status"] == "verified"
    span = data["requirements"][0]["evidence"][0]
    assert sample_text[span["start_offset"]:span["end_offset"]] == "five-page website"
    assert data["requirements"][2]["validation_status"] == "missing_no_quote"

    # Verify raw client text never appears in logs
    for record in caplog.records:
        assert "five-page website" not in record.getMessage()
