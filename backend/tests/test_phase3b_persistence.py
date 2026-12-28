import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth.supabase import AuthenticatedPrincipal, get_current_user_required
from app.db.session import get_db
from app.main import app
from app.schemas.brief import BriefUpdateRequest
from app.services.brief_service import update_brief

client = TestClient(app)


def test_unauthenticated_brief_endpoints_return_401():
    bid = uuid.uuid4()
    assert client.post("/api/v1/briefs", json={"title": "Test"}).status_code == 401
    assert client.get(f"/api/v1/briefs/{bid}").status_code == 401
    assert client.patch(f"/api/v1/briefs/{bid}", json={"expected_version": 1}).status_code == 401
    assert client.delete(f"/api/v1/briefs/{bid}").status_code == 401
    assert client.get(f"/api/v1/briefs/{bid}/revisions").status_code == 401


def test_cross_user_brief_access_denied_403():
    bid = uuid.uuid4()
    ws_id = uuid.uuid4()
    fake_brief = SimpleNamespace(id=bid, workspace_id=ws_id)

    fake_db = MagicMock()
    # First execute: select(Brief) -> returns fake_brief; Second execute: verify_workspace_membership -> None
    fake_db.execute.return_value.scalar_one_or_none.side_effect = [fake_brief, None]

    app.dependency_overrides[get_current_user_required] = lambda: AuthenticatedPrincipal(subject="user-a")
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        res = client.get(f"/api/v1/briefs/{bid}")
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_optimistic_concurrency_conflict_returns_409():
    bid = uuid.uuid4()
    ws_id = uuid.uuid4()
    fake_user = SimpleNamespace(id=uuid.uuid4())
    fake_brief = SimpleNamespace(
        id=bid,
        workspace_id=ws_id,
        title="Old",
        domain="software",
        status="draft",
        version=2,
        brief_content={},
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    fake_db = MagicMock()
    fake_db.execute.return_value.scalar_one_or_none.side_effect = [fake_brief, fake_user]

    with pytest.raises(HTTPException) as exc:
        update_brief(
            fake_db,
            user_subject="user-a",
            brief_id=bid,
            payload=BriefUpdateRequest(title="New", expected_version=1),
        )
    assert exc.value.status_code == 409
