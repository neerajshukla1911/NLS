from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_required_text(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Value cannot be blank.")
    return cleaned


def _ensure_timezone(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class HealthCheck(BaseModel):
    status: str
    database: str


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    isbn: str | None = Field(default=None, max_length=32)
    description: str | None = Field(default=None, max_length=2000)
    published_year: int | None = Field(default=None, ge=1450)
    total_copies: int = Field(default=1, ge=1, le=5000)

    @field_validator("title", "author")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return _clean_required_text(value)

    @field_validator("isbn", "description", mode="before")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("published_year")
    @classmethod
    def validate_published_year(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if value > datetime.now(timezone.utc).year + 1:
            raise ValueError("Published year cannot be far in the future.")
        return value


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    author: str | None = Field(default=None, min_length=1, max_length=255)
    isbn: str | None = Field(default=None, max_length=32)
    description: str | None = Field(default=None, max_length=2000)
    published_year: int | None = Field(default=None, ge=1450)
    total_copies: int | None = Field(default=None, ge=1, le=5000)

    @field_validator("title", "author")
    @classmethod
    def validate_required_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value)

    @field_validator("isbn", "description", mode="before")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("published_year")
    @classmethod
    def validate_published_year(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if value > datetime.now(timezone.utc).year + 1:
            raise ValueError("Published year cannot be far in the future.")
        return value


class BookSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str


class BookRead(BookSummary):
    model_config = ConfigDict(from_attributes=True)

    isbn: str | None
    description: str | None
    published_year: int | None
    total_copies: int
    available_copies: int
    created_at: datetime
    updated_at: datetime

    @computed_field(return_type=int)
    @property
    def checked_out_copies(self) -> int:
        return self.total_copies - self.available_copies


class BookListResponse(BaseModel):
    items: list[BookRead]
    total: int
    limit: int
    offset: int

    @computed_field(return_type=bool)
    @property
    def has_more(self) -> bool:
        return self.offset + len(self.items) < self.total


class MemberBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=120)
    last_name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=1000)
    is_active: bool = True

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        return _clean_required_text(value)

    @field_validator("phone", "address", mode="before")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_required_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value)

    @field_validator("phone", "address", mode="before")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class MemberSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr

    @computed_field(return_type=str)
    @property
    def display_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class MemberRead(MemberSummary):
    model_config = ConfigDict(from_attributes=True)

    phone: str | None
    address: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MemberListResponse(BaseModel):
    items: list[MemberRead]
    total: int
    limit: int
    offset: int

    @computed_field(return_type=bool)
    @property
    def has_more(self) -> bool:
        return self.offset + len(self.items) < self.total


class BorrowBookRequest(BaseModel):
    book_id: int = Field(..., ge=1)
    member_id: int = Field(..., ge=1)
    due_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("due_at")
    @classmethod
    def normalize_due_at(cls, value: datetime | None) -> datetime | None:
        return _ensure_timezone(value)

    @field_validator("notes", mode="before")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class ReturnBookRequest(BaseModel):
    returned_at: datetime | None = None

    @field_validator("returned_at")
    @classmethod
    def normalize_returned_at(cls, value: datetime | None) -> datetime | None:
        return _ensure_timezone(value)


class LoanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    borrowed_at: datetime
    due_at: datetime
    returned_at: datetime | None
    notes: str | None
    book: BookSummary
    member: MemberSummary

    @computed_field(return_type=bool)
    @property
    def is_overdue(self) -> bool:
        return self.returned_at is None and self.due_at < datetime.now(timezone.utc)


class LoanListResponse(BaseModel):
    items: list[LoanRead]
    total: int
    limit: int
    offset: int

    @computed_field(return_type=bool)
    @property
    def has_more(self) -> bool:
        return self.offset + len(self.items) < self.total


class DashboardSummary(BaseModel):
    books_total: int
    members_total: int
    active_loans_total: int
    overdue_loans_total: int
    total_copies: int
    available_copies: int
    checked_out_copies: int
