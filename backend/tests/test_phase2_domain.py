from fastapi.testclient import TestClient
from app.ai.base import ProviderError, RawExtractedItem, RawExtractionPayload
from app.core.idempotency import idempotency_store
from app.core.rate_limit import rate_limiter
from app.domain.classifier import enforce_classification_rules
from app.domain.contradictions import detect_contradictions
from app.domain.templates import enrich_and_rank_questions
from app.main import app
from app.schemas.analysis import ClientQuestion

client = TestClient(app)


def test_optional_requirement_cannot_be_confirmed():
    item = RawExtractedItem(
        title="Dark mode",
        description="Optional dark mode support.",
        category="features",
        classification="confirmed",
        supporting_quotes=["optional dark mode"],
        is_optional=True,
        is_excluded=False,
    )
    res = enforce_classification_rules("req-1", item, "We might want optional dark mode later.")
    assert res.classification == "unclear"
    assert "Optional item" in (res.notes or "")


def test_explicit_exclusion_preserved():
    item = RawExtractedItem(
        title="No mobile app",
        description="Mobile app is explicitly excluded.",
        category="constraints",
        classification="confirmed",
        supporting_quotes=["no mobile app"],
        is_optional=False,
        is_excluded=True,
    )
    res = enforce_classification_rules("req-1", item, "Build a web portal, no mobile app.")
    assert res.classification == "excluded"
    assert "Explicitly excluded" in (res.notes or "")


def test_contradiction_detection_preserves_both_sides():
    source = "We need 5 pages for the site. Actually keep it to 3 pages max."
    r1 = enforce_classification_rules(
        "req-1",
        RawExtractedItem(
            title="Initial page count",
            description="5 pages",
            category="deliverables",
            classification="confirmed",
            supporting_quotes=["5 pages"],
            is_optional=False,
            is_excluded=False,
        ),
        source,
    )
    r2 = enforce_classification_rules(
        "req-2",
        RawExtractedItem(
            title="Max page count",
            description="3 pages",
            category="constraints",
            classification="confirmed",
            supporting_quotes=["3 pages"],
            is_optional=False,
            is_excluded=False,
        ),
        source,
    )
    flags = detect_contradictions([r1, r2])
    assert len(flags) == 1
    assert flags[0].quote_a == "5 pages"
    assert flags[0].quote_b == "3 pages"


def test_domain_templates_and_priority_ranking():
    q_low = ClientQuestion(id="q-1", question="Preferred font?", why_it_matters="Nice to know.", priority="P2")
    req_missing = enforce_classification_rules(
        "req-1",
        RawExtractedItem(
            title="Target audience",
            description="Missing",
            category="constraints",
            classification="missing",
            supporting_quotes=[],
            is_optional=False,
            is_excluded=False,
        ),
        "Launch a marketing campaign.",
    )
    ranked = enrich_and_rank_questions("marketing", [q_low], [req_missing])
    assert ranked[0].priority == "P0"
    assert ranked[-1].priority == "P2"


def test_idempotency_prevents_duplicate_inference(monkeypatch):
    rate_limiter.reset()
    idempotency_store.reset()
    calls = {"count": 0}

    class _CountingProvider:
        def extract(self, source_text: str):
            calls["count"] += 1
            return RawExtractionPayload(domain="general", requirements=[], questions=[])

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _CountingProvider())

    payload = {"source_text": "Build a five-page website.", "idempotency_key": "idem-123"}
    r1 = client.post("/api/v1/analyses", json=payload)
    r2 = client.post("/api/v1/analyses", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["analysis_id"] == r2.json()["analysis_id"]
    assert calls["count"] == 1


def test_rate_limit_enforcement(monkeypatch):
    rate_limiter.reset()

    class _FastProvider:
        def extract(self, source_text: str):
            return RawExtractionPayload(domain="general", requirements=[], questions=[])

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _FastProvider())

    for _ in range(10):
        res = client.post("/api/v1/analyses", json={"source_text": "Build a five-page website."})
        assert res.status_code == 200

    blocked = client.post("/api/v1/analyses", json={"source_text": "Build a five-page website."})
    assert blocked.status_code == 429


def test_provider_failure_returns_503(monkeypatch):
    rate_limiter.reset()

    class _FailingProvider:
        def extract(self, source_text: str):
            raise ProviderError("Ollama connection refused")

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _FailingProvider())
    res = client.post("/api/v1/analyses", json={"source_text": "Build a five-page website."})
    assert res.status_code == 503
