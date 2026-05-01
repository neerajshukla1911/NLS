export type Book = {
  id: number;
  title: string;
  author: string;
  isbn: string | null;
  description: string | null;
  published_year: number | null;
  total_copies: number;
  available_copies: number;
  checked_out_copies: number;
  created_at: string;
  updated_at: string;
};

export type Member = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  address: string | null;
  is_active: boolean;
  display_name: string;
  created_at: string;
  updated_at: string;
};

export type Loan = {
  id: number;
  borrowed_at: string;
  due_at: string;
  returned_at: string | null;
  notes: string | null;
  is_overdue: boolean;
  book: {
    id: number;
    title: string;
    author: string;
  };
  member: {
    id: number;
    first_name: string;
    last_name: string;
    email: string;
    display_name: string;
  };
};

export type DashboardSummary = {
  books_total: number;
  members_total: number;
  active_loans_total: number;
  overdue_loans_total: number;
  total_copies: number;
  available_copies: number;
  checked_out_copies: number;
};

export type PaginatedResponse<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

export type BookPayload = {
  title: string;
  author: string;
  isbn?: string | null;
  description?: string | null;
  published_year?: number;
  total_copies: number;
};

export type MemberPayload = {
  first_name: string;
  last_name: string;
  email: string;
  phone?: string | null;
  address?: string | null;
  is_active: boolean;
};

export type BorrowBookPayload = {
  book_id: number;
  member_id: number;
  due_at?: string;
  notes?: string;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

function buildQuery(
  params: Record<string, string | number | boolean | null | undefined>,
) {
  const searchParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") {
      return;
    }
    searchParams.set(key, String(value));
  });

  const serialized = searchParams.toString();
  return serialized ? `?${serialized}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const fallbackMessage = `Request failed with status ${response.status}.`;
    const errorBody = (await response.json().catch(() => null)) as
      | { detail?: string | { msg?: string }[] }
      | null;

    if (typeof errorBody?.detail === "string") {
      throw new Error(errorBody.detail);
    }

    if (Array.isArray(errorBody?.detail) && errorBody.detail.length > 0) {
      const [firstError] = errorBody.detail;
      throw new Error(firstError.msg ?? fallbackMessage);
    }

    throw new Error(fallbackMessage);
  }

  return (await response.json()) as T;
}

export function getSummary() {
  return request<DashboardSummary>("/summary");
}

export function listBooks(filters: {
  availableOnly?: boolean;
  limit?: number;
  offset?: number;
} = {}) {
  return request<PaginatedResponse<Book>>(
    `/books${buildQuery({
      available_only: filters.availableOnly,
      limit: filters.limit,
      offset: filters.offset,
    })}`,
  );
}

export function createBook(payload: BookPayload) {
  return request<Book>("/books", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateBook(bookId: number, payload: Partial<BookPayload>) {
  return request<Book>(`/books/${bookId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listMembers(filters: {
  activeOnly?: boolean;
  limit?: number;
  offset?: number;
} = {}) {
  return request<PaginatedResponse<Member>>(
    `/members${buildQuery({
      active_only: filters.activeOnly,
      limit: filters.limit,
      offset: filters.offset,
    })}`,
  );
}

export function createMember(payload: MemberPayload) {
  return request<Member>("/members", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMember(memberId: number, payload: Partial<MemberPayload>) {
  return request<Member>(`/members/${memberId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listLoans(filters: {
  activeOnly?: boolean;
  overdueOnly?: boolean;
  memberId?: number;
  limit?: number;
  offset?: number;
} = {}) {
  return request<PaginatedResponse<Loan>>(
    `/loans${buildQuery({
      active_only: filters.activeOnly,
      overdue_only: filters.overdueOnly,
      member_id: filters.memberId,
      limit: filters.limit,
      offset: filters.offset,
    })}`,
  );
}

export function borrowBook(payload: BorrowBookPayload) {
  return request<Loan>("/loans/borrow", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function returnBook(loanId: number) {
  return request<Loan>(`/loans/${loanId}/return`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}
