from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import postgresql
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Book, utcnow
from app.schemas import BorrowBookRequest, BookCreate, BookUpdate, MemberCreate, MemberUpdate, ReturnBookRequest
from app.services import (
    _loan_detail_statement,
    borrow_book,
    create_book,
    create_member,
    list_books,
    list_loans,
    list_members,
    return_book,
    update_member,
    update_book,
)


@pytest.fixture
def db_session() -> Session:
    engine = create_engine(
        "sqlite+pysqlite://",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as session:
        yield session


def test_cannot_borrow_when_no_copies_are_available(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="Dune", author="Frank Herbert", total_copies=1),
    )
    member_one = create_member(
        db_session,
        MemberCreate(first_name="Ada", last_name="Lovelace", email="ada@example.com"),
    )
    member_two = create_member(
        db_session,
        MemberCreate(first_name="Grace", last_name="Hopper", email="grace@example.com"),
    )

    borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member_one.id,
            due_at=utcnow() + timedelta(days=14),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        borrow_book(
            db_session,
            BorrowBookRequest(
                book_id=book.id,
                member_id=member_two.id,
                due_at=utcnow() + timedelta(days=14),
            ),
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "No copies are currently available for this book."


def test_returning_a_book_restores_available_copies(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="Beloved", author="Toni Morrison", total_copies=2),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="James", last_name="Baldwin", email="james@example.com"),
    )

    loan = borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=21),
        ),
    )

    returned = return_book(db_session, loan.id, ReturnBookRequest())
    refreshed_book = db_session.get(Book, book.id)

    assert returned.returned_at is not None
    assert refreshed_book is not None
    assert refreshed_book.available_copies == 2


def test_inactive_member_cannot_borrow_books(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="Kindred", author="Octavia Butler", total_copies=1),
    )
    inactive_member = create_member(
        db_session,
        MemberCreate(
            first_name="Robin",
            last_name="Miles",
            email="robin@example.com",
            is_active=False,
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        borrow_book(
            db_session,
            BorrowBookRequest(
                book_id=book.id,
                member_id=inactive_member.id,
                due_at=utcnow() + timedelta(days=14),
            ),
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Inactive members cannot borrow books."


def test_due_date_must_be_in_the_future(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="A Wizard of Earthsea", author="Ursula K. Le Guin", total_copies=1),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="N. K.", last_name="Jemisin", email="nk@example.com"),
    )

    with pytest.raises(HTTPException) as exc_info:
        borrow_book(
            db_session,
            BorrowBookRequest(
                book_id=book.id,
                member_id=member.id,
                due_at=utcnow() - timedelta(minutes=5),
            ),
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Due date must be in the future."


def test_cannot_shrink_total_copies_below_checked_out_count(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="The Left Hand of Darkness", author="Ursula K. Le Guin", total_copies=3),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Octavia", last_name="Butler", email="octavia@example.com"),
    )

    borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=10),
        ),
    )
    borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=10),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        update_book(db_session, book.id, BookUpdate(total_copies=1))

    assert exc_info.value.status_code == 400


def test_member_with_active_loans_cannot_be_deactivated(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="The Fifth Season", author="N. K. Jemisin", total_copies=1),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Ann", last_name="Leckie", email="ann@example.com"),
    )

    borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=7),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        update_member(db_session, member.id, MemberUpdate(is_active=False))

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "This member still has active loans and cannot be deactivated yet."


def test_cannot_return_the_same_loan_twice(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="Station Eleven", author="Emily St. John Mandel", total_copies=1),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Emily", last_name="Wilson", email="emily@example.com"),
    )

    loan = borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=10),
        ),
    )

    return_book(db_session, loan.id, ReturnBookRequest())

    with pytest.raises(HTTPException) as exc_info:
        return_book(db_session, loan.id, ReturnBookRequest())

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "This loan has already been returned."


def test_return_timestamp_cannot_precede_borrow_timestamp(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="The City We Became", author="N. K. Jemisin", total_copies=1),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Tananarive", last_name="Due", email="tananarive@example.com"),
    )

    loan = borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=10),
        ),
    )

    with pytest.raises(HTTPException) as exc_info:
        return_book(
            db_session,
            loan.id,
            ReturnBookRequest(returned_at=loan.borrowed_at - timedelta(minutes=1)),
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Return timestamp cannot be earlier than the borrow timestamp."


def test_list_books_returns_paginated_results_and_available_filter(db_session: Session) -> None:
    dune = create_book(
        db_session,
        BookCreate(title="Dune", author="Frank Herbert", total_copies=2),
    )
    foundation = create_book(
        db_session,
        BookCreate(title="Foundation", author="Isaac Asimov", total_copies=1),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Nnedi", last_name="Okorafor", email="nnedi@example.com"),
    )

    borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=foundation.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=14),
        ),
    )

    first_page = list_books(db_session, limit=1, offset=0)
    available_page = list_books(db_session, available_only=True, limit=10, offset=0)

    assert first_page.total == 2
    assert first_page.limit == 1
    assert first_page.offset == 0
    assert first_page.has_more is True
    assert len(first_page.items) == 1
    assert available_page.total == 1
    assert [book.id for book in available_page.items] == [dune.id]


def test_list_members_returns_paginated_active_members_only(db_session: Session) -> None:
    create_member(
        db_session,
        MemberCreate(first_name="Robin", last_name="Sloan", email="robin@example.com"),
    )
    inactive_member = create_member(
        db_session,
        MemberCreate(
            first_name="Martha",
            last_name="Wells",
            email="martha@example.com",
            is_active=False,
        ),
    )

    page = list_members(db_session, active_only=True, limit=10, offset=0)

    assert page.total == 1
    assert page.has_more is False
    assert all(member.is_active for member in page.items)
    assert all(member.id != inactive_member.id for member in page.items)


def test_list_loans_returns_paginated_results(db_session: Session) -> None:
    book = create_book(
        db_session,
        BookCreate(title="Parable of the Sower", author="Octavia Butler", total_copies=3),
    )
    member = create_member(
        db_session,
        MemberCreate(first_name="Nghi", last_name="Vo", email="nghi@example.com"),
    )

    first_loan = borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=7),
        ),
    )
    second_loan = borrow_book(
        db_session,
        BorrowBookRequest(
            book_id=book.id,
            member_id=member.id,
            due_at=utcnow() + timedelta(days=8),
        ),
    )

    page = list_loans(db_session, active_only=True, limit=1, offset=0)

    assert page.total == 2
    assert page.limit == 1
    assert page.has_more is True
    assert len(page.items) == 1
    assert page.items[0].id in {first_loan.id, second_loan.id}


def test_locked_loan_lookup_avoids_outer_join_sql_on_postgres() -> None:
    unlocked_sql = str(_loan_detail_statement(7).compile(dialect=postgresql.dialect())).lower()
    locked_sql = str(_loan_detail_statement(7, for_update=True).compile(dialect=postgresql.dialect())).lower()

    assert "left outer join" in unlocked_sql
    assert "left outer join" not in locked_sql
    assert "for update of loans" in locked_sql
