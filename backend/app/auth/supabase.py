import uuid
from dataclasses import dataclass
from typing import Optional
import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import Settings, get_settings
from app.db.models import User, WorkspaceMember
from app.db.session import get_db


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    subject: str
    email: Optional[str] = None


_jwks_clients: dict[str, PyJWKClient] = {}


def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    if jwks_url not in _jwks_clients:
        _jwks_clients[jwks_url] = PyJWKClient(jwks_url, cache_keys=True)
    return _jwks_clients[jwks_url]


def verify_supabase_jwt(token: str, settings: Settings) -> AuthenticatedPrincipal:
    if not settings.supabase_jwks_url or not settings.supabase_jwt_issuer:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is not configured.",
        )
    try:
        jwks_client = _get_jwks_client(settings.supabase_jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256", "ES256"],
            audience=settings.supabase_jwt_audience,
            issuer=settings.supabase_jwt_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
        return AuthenticatedPrincipal(subject=str(payload["sub"]), email=payload.get("email"))
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.") from exc


def get_current_user_optional(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> Optional[AuthenticatedPrincipal]:
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header.")
    token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Empty bearer token.")
    return verify_supabase_jwt(token, settings)


def get_current_user_required(
    principal: Optional[AuthenticatedPrincipal] = Depends(get_current_user_optional),
) -> AuthenticatedPrincipal:
    if principal is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    return principal


def verify_workspace_membership(
    db: Session,
    user_subject: str,
    workspace_id: uuid.UUID,
) -> User:
    stmt = (
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(
            User.auth_provider_subject == user_subject,
            WorkspaceMember.workspace_id == workspace_id,
        )
    )
    user = db.execute(stmt).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace access denied.")
    return user
