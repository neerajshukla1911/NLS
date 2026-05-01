from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..dependencies import get_db
from .. import schemas, services

router = APIRouter(prefix="/loans", tags=["Loans"])
settings = get_settings()


@router.get("", response_model=schemas.LoanListResponse)
def list_loans(
    active_only: bool = Query(default=False),
    overdue_only: bool = Query(default=False),
    member_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> schemas.LoanListResponse:
    return services.list_loans(
        db,
        active_only=active_only,
        overdue_only=overdue_only,
        member_id=member_id,
        limit=limit,
        offset=offset,
    )


@router.post("/borrow", response_model=schemas.LoanRead, status_code=status.HTTP_201_CREATED)
def borrow_book(
    payload: schemas.BorrowBookRequest,
    db: Session = Depends(get_db),
) -> schemas.LoanRead:
    return services.borrow_book(db, payload)


@router.post("/{loan_id}/return", response_model=schemas.LoanRead)
def return_book(
    loan_id: int,
    payload: schemas.ReturnBookRequest,
    db: Session = Depends(get_db),
) -> schemas.LoanRead:
    return services.return_book(db, loan_id, payload)
