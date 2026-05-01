#!/usr/bin/env python3
"""Example stdlib client for the Neighborhood Library Service API.

This script creates demo records, calls every backend endpoint, and optionally
exercises a few expected failure cases so integrations can copy the same error
handling patterns.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class ApiError(RuntimeError):
    def __init__(self, status: int, detail: str, body: Any | None = None) -> None:
        self.status = status
        self.detail = detail
        self.body = body
        super().__init__(f"HTTP {status}: {detail}")


def _json_default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _normalize_path(path: str) -> str:
    return path if path.startswith("/") else f"/{path}"


def _parse_response_body(raw: str) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _extract_error_detail(body: Any, fallback: str) -> str:
    if isinstance(body, dict) and "detail" in body:
        detail = body["detail"]
        if isinstance(detail, str):
            return detail
        return json.dumps(detail, ensure_ascii=True)
    return fallback


class LibraryApiClient:
    def __init__(self, base_url: str = "http://localhost:8000", api_prefix: str = "/api", timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_prefix = f"/{api_prefix.strip('/')}" if api_prefix else ""
        self.timeout = timeout

    def _build_url(self, path: str, *, api: bool = True, params: dict[str, Any] | None = None) -> str:
        normalized_path = _normalize_path(path)
        url = f"{self.base_url}{self.api_prefix if api else ''}{normalized_path}"
        if params:
            query_params = []
            for key, value in params.items():
                if value is None:
                    continue
                if isinstance(value, bool):
                    value = str(value).lower()
                query_params.append((key, value))
            if query_params:
                url = f"{url}?{urlencode(query_params, doseq=True)}"
        return url

    def _request(
        self,
        method: str,
        path: str,
        *,
        api: bool = True,
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        url = self._build_url(path, api=api, params=params)
        headers = {"Accept": "application/json"}
        data = None

        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload, default=_json_default).encode("utf-8")

        request = Request(url, data=data, headers=headers, method=method)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_body = response.read().decode("utf-8")
        except HTTPError as exc:
            raw_body = exc.read().decode("utf-8", errors="replace")
            body = _parse_response_body(raw_body)
            detail = _extract_error_detail(body, str(exc.reason))
            raise ApiError(exc.code, detail, body) from exc
        except URLError as exc:
            raise RuntimeError(
                f"Could not reach {url}. Start the backend first or pass --base-url. "
                f"Underlying error: {exc.reason}"
            ) from exc

        return _parse_response_body(raw_body)

    def root(self) -> Any:
        return self._request("GET", "/", api=False)

    def health(self) -> Any:
        return self._request("GET", "/health", api=False)

    def get_summary(self) -> Any:
        return self._request("GET", "/summary")

    def list_books(self, *, limit: int = 50, offset: int = 0, available_only: bool = False) -> Any:
        return self._request(
            "GET",
            "/books",
            params={"limit": limit, "offset": offset, "available_only": available_only},
        )

    def create_book(self, payload: dict[str, Any]) -> Any:
        return self._request("POST", "/books", payload=payload)

    def get_book(self, book_id: int) -> Any:
        return self._request("GET", f"/books/{book_id}")

    def update_book(self, book_id: int, payload: dict[str, Any]) -> Any:
        return self._request("PUT", f"/books/{book_id}", payload=payload)

    def list_members(self, *, limit: int = 50, offset: int = 0, active_only: bool = False) -> Any:
        return self._request(
            "GET",
            "/members",
            params={"limit": limit, "offset": offset, "active_only": active_only},
        )

    def create_member(self, payload: dict[str, Any]) -> Any:
        return self._request("POST", "/members", payload=payload)

    def get_member(self, member_id: int) -> Any:
        return self._request("GET", f"/members/{member_id}")

    def update_member(self, member_id: int, payload: dict[str, Any]) -> Any:
        return self._request("PUT", f"/members/{member_id}", payload=payload)

    def get_member_loans(self, member_id: int, *, limit: int = 50, offset: int = 0, active_only: bool = False) -> Any:
        return self._request(
            "GET",
            f"/members/{member_id}/loans",
            params={"limit": limit, "offset": offset, "active_only": active_only},
        )

    def list_loans(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        active_only: bool = False,
        overdue_only: bool = False,
        member_id: int | None = None,
    ) -> Any:
        return self._request(
            "GET",
            "/loans",
            params={
                "limit": limit,
                "offset": offset,
                "active_only": active_only,
                "overdue_only": overdue_only,
                "member_id": member_id,
            },
        )

    def borrow_book(self, payload: dict[str, Any]) -> Any:
        return self._request("POST", "/loans/borrow", payload=payload)

    def return_book(self, loan_id: int, payload: dict[str, Any] | None = None) -> Any:
        return self._request("POST", f"/loans/{loan_id}/return", payload=payload or {})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a complete demo of the Neighborhood Library Service backend APIs."
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Backend base URL, for example http://localhost:8000",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP request timeout in seconds",
    )
    parser.add_argument(
        "--exercise-errors",
        action="store_true",
        help="Also trigger a few expected 400/409 error responses to show client-side handling",
    )
    return parser.parse_args()


def print_json(title: str, payload: Any) -> None:
    print(f"\n== {title} ==")
    print(json.dumps(payload, indent=2, sort_keys=True))


def expect_api_error(label: str, operation: Callable[[], Any], expected_status: int) -> None:
    try:
        operation()
    except ApiError as exc:
        if exc.status != expected_status:
            raise
        print(f"\n[expected] {label}: HTTP {exc.status} - {exc.detail}")
        return
    raise RuntimeError(f"{label} unexpectedly succeeded; expected HTTP {expected_status}.")


def parse_api_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main() -> int:
    args = parse_args()
    client = LibraryApiClient(base_url=args.base_url, timeout=args.timeout)

    run_tag = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    future_due_at = datetime.now(timezone.utc) + timedelta(days=14)
    past_due_at = datetime.now(timezone.utc) - timedelta(minutes=5)

    print_json("Root", client.root())
    print_json("Health", client.health())
    print_json("Summary before changes", client.get_summary())

    book = client.create_book(
        {
            "title": f"API Demo Book {run_tag}",
            "author": "NLS Example Client",
            "isbn": f"demo-{run_tag}",
            "description": "Created by backend/examples/api_client.py",
            "published_year": 2026,
            "total_copies": 1,
        }
    )
    print_json("Created book", book)
    print_json("Books", client.list_books(limit=10))
    print_json("Fetched book", client.get_book(book["id"]))

    book = client.update_book(
        book["id"],
        {
            "description": "Updated from the stdlib API client example.",
            "published_year": 2025,
        },
    )
    print_json("Updated book", book)

    member = client.create_member(
        {
            "first_name": "Demo",
            "last_name": "Borrower",
            "email": f"borrower-{run_tag}@example.com",
        }
    )
    second_member = client.create_member(
        {
            "first_name": "Demo",
            "last_name": "Backup",
            "email": f"backup-{run_tag}@example.com",
        }
    )
    print_json("Members", client.list_members(limit=10))
    print_json("Active members", client.list_members(limit=10, active_only=True))
    print_json("Fetched member", client.get_member(member["id"]))

    member = client.update_member(
        member["id"],
        {
            "phone": "+1-555-0100",
            "address": "101 Library Lane",
        },
    )
    print_json("Updated member", member)
    print_json("Loans before borrowing", client.list_loans(limit=10, active_only=True))

    inactive_member = None
    if args.exercise_errors:
        inactive_member = client.create_member(
            {
                "first_name": "Demo",
                "last_name": "Inactive",
                "email": f"inactive-{run_tag}@example.com",
                "is_active": False,
            }
        )

        expect_api_error(
            "Inactive member borrow attempt",
            lambda: client.borrow_book(
                {
                    "book_id": book["id"],
                    "member_id": inactive_member["id"],
                    "due_at": future_due_at,
                }
            ),
            400,
        )
        expect_api_error(
            "Past due date borrow attempt",
            lambda: client.borrow_book(
                {
                    "book_id": book["id"],
                    "member_id": second_member["id"],
                    "due_at": past_due_at,
                }
            ),
            400,
        )

    loan = client.borrow_book(
        {
            "book_id": book["id"],
            "member_id": member["id"],
            "due_at": future_due_at,
            "notes": "Demo loan from backend/examples/api_client.py",
        }
    )
    print_json("Borrowed book", loan)
    print_json("Loans", client.list_loans(limit=10))
    print_json("Active loans", client.list_loans(limit=10, active_only=True))
    print_json("Member loan history", client.get_member_loans(member["id"], limit=10))

    if args.exercise_errors:
        expect_api_error(
            "Borrowing a title with no copies left",
            lambda: client.borrow_book(
                {
                    "book_id": book["id"],
                    "member_id": second_member["id"],
                    "due_at": future_due_at,
                }
            ),
            409,
        )
        expect_api_error(
            "Deactivating a member with an active loan",
            lambda: client.update_member(member["id"], {"is_active": False}),
            400,
        )

        borrowed_at = parse_api_datetime(loan["borrowed_at"])
        expect_api_error(
            "Returning a loan before its borrow timestamp",
            lambda: client.return_book(
                loan["id"],
                {"returned_at": borrowed_at - timedelta(minutes=1)},
            ),
            400,
        )

    returned_loan = client.return_book(loan["id"])
    print_json("Returned loan", returned_loan)

    if args.exercise_errors:
        expect_api_error(
            "Returning the same loan twice",
            lambda: client.return_book(loan["id"]),
            400,
        )

    member = client.update_member(member["id"], {"is_active": False})
    print_json("Deactivated member after return", member)
    print_json("Member loan history after return", client.get_member_loans(member["id"], limit=10))
    print_json("Summary after changes", client.get_summary())

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ApiError as exc:
        print(f"API request failed: HTTP {exc.status} - {exc.detail}", file=sys.stderr)
        if exc.body is not None:
            print(json.dumps(exc.body, indent=2, sort_keys=True), file=sys.stderr)
        raise SystemExit(1) from exc
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
