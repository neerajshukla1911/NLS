from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..dependencies import get_db
from .. import schemas, services

router = APIRouter(prefix="/members", tags=["Members"])
settings = get_settings()


@router.get("", response_model=schemas.MemberListResponse)
def list_members(
    active_only: bool = Query(default=False),
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> schemas.MemberListResponse:
    return services.list_members(
        db,
        active_only=active_only,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=schemas.MemberRead, status_code=status.HTTP_201_CREATED)
def create_member(
    payload: schemas.MemberCreate,
    db: Session = Depends(get_db),
) -> schemas.MemberRead:
    return services.create_member(db, payload)


@router.get("/{member_id}", response_model=schemas.MemberRead)
def get_member(member_id: int, db: Session = Depends(get_db)) -> schemas.MemberRead:
    return services.get_member(db, member_id)


@router.put("/{member_id}", response_model=schemas.MemberRead)
def update_member(
    member_id: int,
    payload: schemas.MemberUpdate,
    db: Session = Depends(get_db),
) -> schemas.MemberRead:
    return services.update_member(db, member_id, payload)


@router.get("/{member_id}/loans", response_model=schemas.LoanListResponse)
def get_member_loans(
    member_id: int,
    active_only: bool = Query(default=False),
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> schemas.LoanListResponse:
    return services.list_loans(
        db,
        member_id=member_id,
        active_only=active_only,
        limit=limit,
        offset=offset,
    )
