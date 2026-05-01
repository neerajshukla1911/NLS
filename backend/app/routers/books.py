from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from ..dependencies import get_db
from ..config import get_settings
from .. import schemas, services

router = APIRouter(prefix="/books", tags=["Books"])
settings = get_settings()


@router.get("", response_model=schemas.BookListResponse)
def list_books(
    available_only: bool = Query(default=False),
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> schemas.BookListResponse:
    return services.list_books(
        db,
        available_only=available_only,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=schemas.BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: schemas.BookCreate, db: Session = Depends(get_db)) -> schemas.BookRead:
    return services.create_book(db, payload)


@router.get("/{book_id}", response_model=schemas.BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)) -> schemas.BookRead:
    return services.get_book(db, book_id)


@router.put("/{book_id}", response_model=schemas.BookRead)
def update_book(
    book_id: int,
    payload: schemas.BookUpdate,
    db: Session = Depends(get_db),
) -> schemas.BookRead:
    return services.update_book(db, book_id, payload)
