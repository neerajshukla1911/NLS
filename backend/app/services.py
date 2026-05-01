from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from .config import get_settings
from .models import Book, Loan, Member
from .schemas import (
    BookCreate,
    BookListResponse,
    BookUpdate,
    BorrowBookRequest,
    DashboardSummary,
    MemberCreate,
    MemberListResponse,
    MemberUpdate,
    LoanListResponse,
    ReturnBookRequest,
)

settings = get_settings()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _commit_with_conflict_message(db: Session, detail: str) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail) from exc


def _count_for_statement(db: Session, stmt) -> int:
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    return db.scalar(count_stmt) or 0


def _get_book(db: Session, book_id: int, *, for_update: bool = False) -> Book:
    stmt = select(Book).where(Book.id == book_id)
    if for_update:
        stmt = stmt.with_for_update()
    book = db.execute(stmt).scalar_one_or_none()
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found.")
    return book


def _get_member(db: Session, member_id: int, *, for_update: bool = False) -> Member:
    stmt = select(Member).where(Member.id == member_id)
    if for_update:
        stmt = stmt.with_for_update()
    member = db.execute(stmt).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    return member


def _loan_detail_statement(loan_id: int, *, for_update: bool = False):
    load_options = (
        (selectinload(Loan.book), selectinload(Loan.member))
        if for_update
        else (joinedload(Loan.book), joinedload(Loan.member))
    )
    stmt = select(Loan).options(*load_options).where(Loan.id == loan_id)
    if for_update:
        stmt = stmt.with_for_update(of=Loan)
    return stmt


def _get_loan(db: Session, loan_id: int, *, for_update: bool = False) -> Loan:
    stmt = _loan_detail_statement(loan_id, for_update=for_update)
    loan = db.execute(stmt).unique().scalar_one_or_none()
    if loan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found.")
    return loan


def list_books(
    db: Session,
    *,
    available_only: bool = False,
    limit: int,
    offset: int,
) -> BookListResponse:
    stmt = select(Book)

    if available_only:
        stmt = stmt.where(Book.available_copies > 0)

    total = _count_for_statement(db, stmt)
    paged_stmt = stmt.order_by(Book.title.asc(), Book.author.asc(), Book.id.asc()).offset(offset).limit(limit)
    items = list(db.scalars(paged_stmt).all())

    return BookListResponse(items=items, total=total, limit=limit, offset=offset)


def get_book(db: Session, book_id: int) -> Book:
    return _get_book(db, book_id)


def create_book(db: Session, payload: BookCreate) -> Book:
    book = Book(
        title=payload.title,
        author=payload.author,
        isbn=payload.isbn,
        description=payload.description,
        published_year=payload.published_year,
        total_copies=payload.total_copies,
        available_copies=payload.total_copies,
    )
    db.add(book)
    _commit_with_conflict_message(db, "A book with this ISBN already exists.")
    db.refresh(book)
    return book


def update_book(db: Session, book_id: int, payload: BookUpdate) -> Book:
    book = _get_book(db, book_id)
    updates = payload.model_dump(exclude_unset=True)

    if "total_copies" in updates:
        new_total = updates["total_copies"]
        checked_out = book.total_copies - book.available_copies
        if new_total < checked_out:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Total copies cannot be reduced below the number currently checked out.",
            )
        book.available_copies = new_total - checked_out
        book.total_copies = new_total

    for field_name, value in updates.items():
        if field_name == "total_copies":
            continue
        setattr(book, field_name, value)

    _commit_with_conflict_message(db, "A book with this ISBN already exists.")
    db.refresh(book)
    return book


def list_members(
    db: Session,
    *,
    active_only: bool = False,
    limit: int,
    offset: int,
) -> MemberListResponse:
    stmt = select(Member)

    if active_only:
        stmt = stmt.where(Member.is_active.is_(True))

    total = _count_for_statement(db, stmt)
    paged_stmt = stmt.order_by(Member.last_name.asc(), Member.first_name.asc(), Member.id.asc()).offset(offset).limit(limit)
    items = list(db.scalars(paged_stmt).all())

    return MemberListResponse(items=items, total=total, limit=limit, offset=offset)


def get_member(db: Session, member_id: int) -> Member:
    return _get_member(db, member_id)


def create_member(db: Session, payload: MemberCreate) -> Member:
    member = Member(
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        phone=payload.phone,
        address=payload.address,
        is_active=payload.is_active,
    )
    db.add(member)
    _commit_with_conflict_message(db, "A member with this email already exists.")
    db.refresh(member)
    return member


def update_member(db: Session, member_id: int, payload: MemberUpdate) -> Member:
    member = _get_member(db, member_id)
    updates = payload.model_dump(exclude_unset=True)

    if updates.get("is_active") is False:
        active_loans = db.scalar(
            select(func.count(Loan.id)).where(
                Loan.member_id == member_id,
                Loan.returned_at.is_(None),
            )
        )
        if active_loans:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This member still has active loans and cannot be deactivated yet.",
            )

    for field_name, value in updates.items():
        setattr(member, field_name, value)

    _commit_with_conflict_message(db, "A member with this email already exists.")
    db.refresh(member)
    return member


def list_loans(
    db: Session,
    *,
    active_only: bool = False,
    overdue_only: bool = False,
    member_id: int | None = None,
    limit: int,
    offset: int,
) -> LoanListResponse:
    stmt = select(Loan)

    if active_only:
        stmt = stmt.where(Loan.returned_at.is_(None))

    if overdue_only:
        stmt = stmt.where(
            Loan.returned_at.is_(None),
            Loan.due_at < utcnow(),
        )

    if member_id is not None:
        _get_member(db, member_id)
        stmt = stmt.where(Loan.member_id == member_id)

    total = _count_for_statement(db, stmt)
    paged_stmt = (
        stmt
        .options(joinedload(Loan.book), joinedload(Loan.member))
        .order_by(Loan.borrowed_at.desc(), Loan.id.desc())
        .offset(offset)
        .limit(limit)
    )
    items = list(db.execute(paged_stmt).unique().scalars().all())

    return LoanListResponse(items=items, total=total, limit=limit, offset=offset)


def borrow_book(db: Session, payload: BorrowBookRequest) -> Loan:
    member = _get_member(db, payload.member_id, for_update=True)
    book = _get_book(db, payload.book_id, for_update=True)

    if not member.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive members cannot borrow books.",
        )

    if book.available_copies <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No copies are currently available for this book.",
        )

    due_at = payload.due_at or (utcnow() + timedelta(days=settings.default_loan_days))

    if due_at <= utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Due date must be in the future.",
        )

    loan = Loan(
        book_id=book.id,
        member_id=member.id,
        due_at=due_at,
        notes=payload.notes,
    )
    book.available_copies -= 1
    db.add(loan)
    db.commit()

    return _get_loan(db, loan.id)


def return_book(db: Session, loan_id: int, payload: ReturnBookRequest) -> Loan:
    loan = _get_loan(db, loan_id, for_update=True)

    if loan.returned_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This loan has already been returned.",
        )

    book = _get_book(db, loan.book_id, for_update=True)
    returned_at = payload.returned_at or utcnow()

    if returned_at < loan.borrowed_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Return timestamp cannot be earlier than the borrow timestamp.",
        )

    loan.returned_at = returned_at
    book.available_copies += 1
    db.commit()

    return _get_loan(db, loan.id)


def get_dashboard_summary(db: Session) -> DashboardSummary:
    now = utcnow()
    books_total, total_copies, available_copies = db.execute(
        select(
            func.count(Book.id),
            func.coalesce(func.sum(Book.total_copies), 0),
            func.coalesce(func.sum(Book.available_copies), 0),
        )
    ).one()
    members_total = db.scalar(select(func.count(Member.id))) or 0
    active_loans_total, overdue_loans_total = db.execute(
        select(
            func.coalesce(
                func.sum(case((Loan.returned_at.is_(None), 1), else_=0)),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            Loan.returned_at.is_(None) & (Loan.due_at < now),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
        )
    ).one()

    return DashboardSummary(
        books_total=books_total,
        members_total=members_total,
        active_loans_total=active_loans_total,
        overdue_loans_total=overdue_loans_total,
        total_copies=total_copies,
        available_copies=available_copies,
        checked_out_copies=total_copies - available_copies,
    )
