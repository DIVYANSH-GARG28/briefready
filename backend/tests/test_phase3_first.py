from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.ai.base import ProviderError, RawExtractedItem, RawExtractionPayload
from app.core.idempotency import InMemoryIdempotencyStore, idempotency_store
from app.core.rate_limit import rate_limiter
from app.domain.classifier import enforce_classification_rules
from app.domain.contradictions import detect_contradictions
from app.main import app

client = TestClient(app)


def test_idempotency_rejects_different_body(monkeypatch):
    rate_limiter.reset()
    idempotency_store.reset()

    class _FakeProvider:
        def extract(self, source_text: str):
            return RawExtractionPayload(domain="general", requirements=[], questions=[])

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _FakeProvider())

    r1 = client.post("/api/v1/analyses", json={"source_text": "Build a five-page website.", "idempotency_key": "k-1"})
    assert r1.status_code == 200

    r2 = client.post("/api/v1/analyses", json={"source_text": "Build a ten-page mobile app.", "idempotency_key": "k-1"})
    assert r2.status_code == 409


def test_idempotency_concurrent_duplicate_requests(monkeypatch):
    rate_limiter.reset()
    idempotency_store.reset()
    calls = {"count": 0}

    class _SlowProvider:
        def extract(self, source_text: str):
            calls["count"] += 1
            return RawExtractionPayload(domain="general", requirements=[], questions=[])

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _SlowProvider())

    payload = {"source_text": "Build a five-page website.", "idempotency_key": "k-concurrent"}
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: client.post("/api/v1/analyses", json=payload), range(4)))

    assert all(r.status_code == 200 for r in results)
    ids = {r.json()["analysis_id"] for r in results}
    assert len(ids) == 1


def test_idempotency_ttl_cleanup_and_failed_request_not_cached(monkeypatch):
    rate_limiter.reset()
    store = InMemoryIdempotencyStore(ttl_seconds=0)
    assert store.get("k", "abc") is None

    class _FailingProvider:
        def extract(self, source_text: str):
            raise ProviderError("Outage")

    monkeypatch.setattr("app.services.analysis_service.get_extraction_provider", lambda s: _FailingProvider())
    r_fail = client.post("/api/v1/analyses", json={"source_text": "Build a five-page website.", "idempotency_key": "k-fail"})
    assert r_fail.status_code == 503
    assert idempotency_store.get("guest:testclient:k-fail", "Build a five-page website.") is None


def test_adversarial_classification_preferred_optional_excluded_contradictory():
    source = "We prefer dark mode. Mobile app is excluded. Need 5 pages, max 3 pages."
    r_pref = enforce_classification_rules(
        "req-1",
        RawExtractedItem(
            title="Dark mode",
            description="Preferred dark mode",
            category="features",
            classification="confirmed",
            supporting_quotes=["prefer dark mode"],
            is_optional=True,
            is_excluded=False,
        ),
        source,
    )
    assert r_pref.classification == "unclear"

    r_excl = enforce_classification_rules(
        "req-2",
        RawExtractedItem(
            title="Mobile app",
            description="Excluded",
            category="constraints",
            classification="confirmed",
            supporting_quotes=["Mobile app is excluded"],
            is_optional=False,
            is_excluded=True,
        ),
        source,
    )
    assert "Explicitly excluded" in (r_excl.notes or "")

    r_p1 = enforce_classification_rules(
        "req-3",
        RawExtractedItem(
            title="Pages 5",
            description="5 pages",
            category="deliverables",
            classification="confirmed",
            supporting_quotes=["5 pages"],
            is_optional=False,
            is_excluded=False,
        ),
        source,
    )
    r_p2 = enforce_classification_rules(
        "req-4",
        RawExtractedItem(
            title="Pages 3",
            description="3 pages",
            category="constraints",
            classification="confirmed",
            supporting_quotes=["3 pages"],
            is_optional=False,
            is_excluded=False,
        ),
        source,
    )
    flags = detect_contradictions([r_p1, r_p2])
    assert len(flags) == 1
