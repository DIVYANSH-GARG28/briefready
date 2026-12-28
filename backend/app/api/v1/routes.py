import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.ai.base import ProviderError
from app.ai.provider import ProviderQuotaError
from app.auth.supabase import (
    AuthenticatedPrincipal,
    get_current_user_optional,
    get_current_user_required,
)
from app.core.config import Settings, get_settings
from app.core.idempotency import idempotency_store
from app.core.rate_limit import rate_limiter
from app.db.models import Brief, User
from app.db.session import get_db
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.schemas.brief import BriefCreateRequest, BriefResponse, BriefRevisionResponse, BriefUpdateRequest
from app.services.analysis_service import process_analysis
from app.services.brief_service import (
    create_brief as svc_create_brief,
    delete_brief as svc_delete_brief,
    get_brief as svc_get_brief,
    list_revisions as svc_list_revisions,
    update_brief as svc_update_brief,
)

router = APIRouter()


@router.post("/analyses", response_model=AnalysisResponse, status_code=status.HTTP_200_OK)
def create_analysis(
    request: Request,
    payload: AnalysisRequest,
    principal: Optional[AuthenticatedPrincipal] = Depends(get_current_user_optional),
    settings: Settings = Depends(get_settings),
) -> AnalysisResponse:
    if len(payload.source_text) > settings.max_request_chars:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Request exceeds maximum length of {settings.max_request_chars} characters.",
        )

    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"user:{principal.subject}" if principal else f"guest:{client_ip}"
    limit = settings.rate_limit_auth_per_minute if principal else settings.rate_limit_guest_per_minute
    rate_limiter.check(rate_key, limit=limit)

    if payload.idempotency_key:
        scoped_key = f"{rate_key}:{payload.idempotency_key}"
        cached = idempotency_store.get(scoped_key, payload.source_text)
        if cached is not None:
            return cached

    try:
        result = process_analysis(
            source_text=payload.source_text,
            settings=settings,
            is_guest=(principal is None),
        )
        if payload.idempotency_key:
            idempotency_store.set(f"{rate_key}:{payload.idempotency_key}", payload.source_text, result)
        return result
    except ProviderQuotaError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    except ProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Analysis processing failed. Please try again.",
        ) from exc


@router.get("/briefs")
def list_briefs(
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> dict:
    user = db.execute(
        select(User).where(User.auth_provider_subject == principal.subject)
    ).scalar_one_or_none()
    if user is None:
        return {"items": []}

    briefs = db.execute(
        select(Brief).where(Brief.created_by == user.id).order_by(Brief.created_at.desc()).limit(25)
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(b.id),
                "title": b.title,
                "domain": b.domain,
                "status": b.status,
                "version": b.version,
                "created_at": b.created_at.isoformat(),
            }
            for b in briefs
        ]
    }


@router.post("/briefs", response_model=BriefResponse, status_code=status.HTTP_201_CREATED)
def create_brief_endpoint(
    payload: BriefCreateRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> BriefResponse:
    return svc_create_brief(db, principal.subject, payload)


@router.get("/briefs/{brief_id}", response_model=BriefResponse)
def get_brief_endpoint(
    brief_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> BriefResponse:
    return svc_get_brief(db, principal.subject, brief_id)


@router.patch("/briefs/{brief_id}", response_model=BriefResponse)
def update_brief_endpoint(
    brief_id: uuid.UUID,
    payload: BriefUpdateRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> BriefResponse:
    return svc_update_brief(db, principal.subject, brief_id, payload)


@router.delete("/briefs/{brief_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_brief_endpoint(
    brief_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> Response:
    svc_delete_brief(db, principal.subject, brief_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/briefs/{brief_id}/revisions", response_model=list[BriefRevisionResponse])
def list_revisions_endpoint(
    brief_id: uuid.UUID,
    principal: AuthenticatedPrincipal = Depends(get_current_user_required),
    db: Session = Depends(get_db),
) -> list[BriefRevisionResponse]:
    return svc_list_revisions(db, principal.subject, brief_id)
