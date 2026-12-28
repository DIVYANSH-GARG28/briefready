import uuid
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth.supabase import verify_workspace_membership
from app.db.models import Brief, BriefRevision, User, Workspace, WorkspaceMember
from app.schemas.brief import BriefCreateRequest, BriefResponse, BriefRevisionResponse, BriefUpdateRequest


def _to_brief_response(b: Brief) -> BriefResponse:
    return BriefResponse(
        id=str(b.id),
        workspace_id=str(b.workspace_id),
        title=b.title,
        domain=b.domain,
        status=b.status,
        version=b.version,
        brief_content=b.brief_content,
        created_at=b.created_at.isoformat(),
        updated_at=b.updated_at.isoformat(),
    )


def get_or_create_personal_workspace(db: Session, user_subject: str) -> tuple[User, Workspace]:
    user = db.execute(select(User).where(User.auth_provider_subject == user_subject)).scalar_one_or_none()
    if user is None:
        user = User(auth_provider_subject=user_subject)
        db.add(user)
        db.flush()
        ws = Workspace(name="Personal Workspace", owner_user_id=user.id)
        db.add(ws)
        db.flush()
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
        db.flush()
        return user, ws

    ws = db.execute(
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == user.id)
        .limit(1)
    ).scalar_one_or_none()
    if ws is None:
        ws = Workspace(name="Personal Workspace", owner_user_id=user.id)
        db.add(ws)
        db.flush()
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
        db.flush()
    return user, ws


def create_brief(db: Session, user_subject: str, payload: BriefCreateRequest) -> BriefResponse:
    user, ws = get_or_create_personal_workspace(db, user_subject)
    brief = Brief(
        workspace_id=ws.id,
        created_by=user.id,
        title=payload.title,
        domain=payload.domain,
        status="draft",
        version=1,
        brief_content=payload.brief_content,
    )
    db.add(brief)
    db.flush()

    rev = BriefRevision(
        brief_id=brief.id,
        revision_number=1,
        snapshot={"title": brief.title, "domain": brief.domain, "status": brief.status, "brief_content": brief.brief_content},
        changed_fields=["title", "domain", "brief_content"],
        provenance=payload.provenance,
        created_by=user.id,
    )
    db.add(rev)
    db.commit()
    db.refresh(brief)
    return _to_brief_response(brief)


def _get_authorized_brief(db: Session, user_subject: str, brief_id: uuid.UUID) -> tuple[User, Brief]:
    brief = db.execute(select(Brief).where(Brief.id == brief_id)).scalar_one_or_none()
    if brief is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Brief not found.")
    user = verify_workspace_membership(db, user_subject, brief.workspace_id)
    return user, brief


def get_brief(db: Session, user_subject: str, brief_id: uuid.UUID) -> BriefResponse:
    _, brief = _get_authorized_brief(db, user_subject, brief_id)
    return _to_brief_response(brief)


def update_brief(db: Session, user_subject: str, brief_id: uuid.UUID, payload: BriefUpdateRequest) -> BriefResponse:
    user, brief = _get_authorized_brief(db, user_subject, brief_id)
    if brief.version != payload.expected_version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Version conflict: expected {payload.expected_version}, current is {brief.version}.",
        )

    changed: list[str] = []
    if payload.title is not None and payload.title != brief.title:
        brief.title = payload.title
        changed.append("title")
    if payload.domain is not None and payload.domain != brief.domain:
        brief.domain = payload.domain
        changed.append("domain")
    if payload.status is not None and payload.status != brief.status:
        brief.status = payload.status
        changed.append("status")
    if payload.brief_content is not None:
        brief.brief_content = payload.brief_content
        changed.append("brief_content")

    brief.version += 1
    rev = BriefRevision(
        brief_id=brief.id,
        revision_number=brief.version,
        snapshot={"title": brief.title, "domain": brief.domain, "status": brief.status, "brief_content": brief.brief_content},
        changed_fields=changed,
        provenance=payload.provenance,
        created_by=user.id,
    )
    db.add(rev)
    db.commit()
    db.refresh(brief)
    return _to_brief_response(brief)


def delete_brief(db: Session, user_subject: str, brief_id: uuid.UUID) -> None:
    _, brief = _get_authorized_brief(db, user_subject, brief_id)
    db.delete(brief)
    db.commit()


def list_revisions(db: Session, user_subject: str, brief_id: uuid.UUID) -> list[BriefRevisionResponse]:
    _, brief = _get_authorized_brief(db, user_subject, brief_id)
    revs = db.execute(
        select(BriefRevision)
        .where(BriefRevision.brief_id == brief.id)
        .order_by(BriefRevision.revision_number.asc())
    ).scalars().all()
    return [
        BriefRevisionResponse(
            id=str(r.id),
            brief_id=str(r.brief_id),
            revision_number=r.revision_number,
            snapshot=r.snapshot,
            changed_fields=r.changed_fields,
            provenance=r.provenance,
            created_by=str(r.created_by),
            created_at=r.created_at.isoformat(),
        )
        for r in revs
    ]
