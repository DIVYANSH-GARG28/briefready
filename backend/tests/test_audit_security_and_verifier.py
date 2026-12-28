import time
import uuid
from unittest.mock import MagicMock
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth.supabase import verify_supabase_jwt, verify_workspace_membership
from app.core.config import Settings
from app.domain.verifier import resolve_quote_to_spans
from app.main import app

client = TestClient(app)


def _generate_rsa_pair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def test_invalid_bearer_token_never_downgrades_to_guest():
    res = client.post(
        "/api/v1/analyses",
        headers={"Authorization": "Bearer invalid.jwt.token"},
        json={"source_text": "Build a five-page website for our SaaS."},
    )
    # Must reject invalid token with 401 or 503 (if JWKS unconfigured), NEVER 200 guest
    assert res.status_code in (401, 503)


def test_malformed_auth_header_returns_401():
    res = client.post(
        "/api/v1/analyses",
        headers={"Authorization": "Basic dXNlcjpwYXNz"},
        json={"source_text": "Build a five-page website for our SaaS."},
    )
    assert res.status_code == 401


def test_jwt_validation_enforces_exp_iss_aud(monkeypatch):
    priv, pub = _generate_rsa_pair()
    settings = Settings(
        supabase_jwks_url="https://example.supabase.co/auth/v1/.well-known/jwks.json",
        supabase_jwt_issuer="https://example.supabase.co/auth/v1",
        supabase_jwt_audience="authenticated",
    )
    fake_jwk_client = MagicMock()
    fake_jwk_client.get_signing_key_from_jwt.return_value = MagicMock(key=pub)
    monkeypatch.setattr("app.auth.supabase._get_jwks_client", lambda url: fake_jwk_client)

    now = int(time.time())
    # Valid token
    valid_token = jwt.encode(
        {"sub": "user-a", "iss": settings.supabase_jwt_issuer, "aud": "authenticated", "exp": now + 300},
        priv,
        algorithm="RS256",
    )
    principal = verify_supabase_jwt(valid_token, settings)
    assert principal.subject == "user-a"

    # Expired token
    expired_token = jwt.encode(
        {"sub": "user-a", "iss": settings.supabase_jwt_issuer, "aud": "authenticated", "exp": now - 10},
        priv,
        algorithm="RS256",
    )
    with pytest.raises(HTTPException) as exc_exp:
        verify_supabase_jwt(expired_token, settings)
    assert exc_exp.value.status_code == 401

    # Wrong audience
    wrong_aud = jwt.encode(
        {"sub": "user-a", "iss": settings.supabase_jwt_issuer, "aud": "wrong-aud", "exp": now + 300},
        priv,
        algorithm="RS256",
    )
    with pytest.raises(HTTPException) as exc_aud:
        verify_supabase_jwt(wrong_aud, settings)
    assert exc_aud.value.status_code == 401


def test_cross_workspace_access_denied():
    db = MagicMock()
    db.execute.return_value.scalar_one_or_none.return_value = None
    with pytest.raises(HTTPException) as exc:
        verify_workspace_membership(db, user_subject="user-a", workspace_id=uuid.uuid4())
    assert exc.value.status_code == 403


def test_verifier_rejects_whitespace_punctuation_and_normalization_mismatch():
    source = "Build a café website."
    # NFD normalization mismatch
    assert resolve_quote_to_spans(source, "cafe\u0301 website").is_valid is False
    # Whitespace mismatch
    assert resolve_quote_to_spans(source, "café  website").is_valid is False
    # Punctuation mismatch
    assert resolve_quote_to_spans(source, "café website!").is_valid is False
    # Empty/whitespace
    assert resolve_quote_to_spans(source, "   ").is_valid is False
