"use client";

import {
  FormEvent,
  type Dispatch,
  type ReactNode,
  type SetStateAction,
  useEffect,
  useMemo,
  useState,
} from "react";

import { SectionCard } from "../components/section-card";
import {
  borrowBook,
  createBook,
  createMember,
  getSummary,
  listBooks,
  listLoans,
  listMembers,
  returnBook,
  updateBook as updateBookRecord,
  updateMember as updateMemberRecord,
  type Book,
  type BookPayload,
  type DashboardSummary,
  type Loan,
  type Member,
  type MemberPayload,
  type PaginatedResponse,
} from "../lib/api";

type BookFormState = {
  title: string;
  author: string;
  isbn: string;
  description: string;
  published_year: string;
  total_copies: string;
};

type MemberFormState = {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  address: string;
  is_active: boolean;
};

type BorrowFormState = {
  book_id: string;
  member_id: string;
  due_at: string;
  notes: string;
};

type DashboardTab = "stats" | "books" | "members" | "history";

type BannerState =
  | {
      kind: "success" | "error";
      text: string;
    }
  | null;

const emptyBookForm: BookFormState = {
  title: "",
  author: "",
  isbn: "",
  description: "",
  published_year: "",
  total_copies: "1",
};

const emptyMemberForm: MemberFormState = {
  first_name: "",
  last_name: "",
  email: "",
  phone: "",
  address: "",
  is_active: true,
};

const emptyBorrowForm: BorrowFormState = {
  book_id: "",
  member_id: "",
  due_at: "",
  notes: "",
};

const BOOK_PREVIEW_LIMIT = 50;
const MEMBER_PREVIEW_LIMIT = 50;
const ACTIVE_LOAN_LIMIT = 50;
const LOAN_HISTORY_LIMIT = 50;
const BORROW_OPTION_LIMIT = 200;

type FormStateSetter<T> = Dispatch<SetStateAction<T>>;

const dashboardTabs: Array<{
  key: DashboardTab;
  label: string;
  description: string;
}> = [
  {
    key: "stats",
    label: "Stats",
    description: "Overview metrics and the current desk view.",
  },
  {
    key: "books",
    label: "Books on the shelf",
    description: "Browse the catalog and open edit dialogs for title updates.",
  },
  {
    key: "members",
    label: "Registered library members",
    description: "Review patrons, update records, and manage active status.",
  },
  {
    key: "history",
    label: "Loan history",
    description: "See recent circulation activity across the library.",
  },
];

function getErrorMessage(error: unknown) {
  if (error instanceof Error) {
    return error.message;
  }
  return "Something went wrong while talking to the API.";
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
  }).format(new Date(value));
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function getPreviewSummary<T>(page: PaginatedResponse<T> | null, label: string) {
  if (!page || !page.has_more) {
    return null;
  }
  return `Showing ${page.items.length} of ${page.total} ${label}.`;
}

function BookEditorForm({
  form,
  setForm,
  onSubmit,
  submitLabel,
  busy,
  onCancel,
}: {
  form: BookFormState;
  setForm: FormStateSetter<BookFormState>;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>;
  submitLabel: string;
  busy: boolean;
  onCancel?: () => void;
}) {
  return (
    <form className="form-grid" onSubmit={onSubmit}>
      <label className="field-group">
        <span className="field-label">Title</span>
        <input
          className="text-input"
          value={form.title}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              title: event.target.value,
            }))
          }
          placeholder="The Left Hand of Darkness"
          required
        />
      </label>

      <label className="field-group">
        <span className="field-label">Author</span>
        <input
          className="text-input"
          value={form.author}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              author: event.target.value,
            }))
          }
          placeholder="Ursula K. Le Guin"
          required
        />
      </label>

      <label className="field-group">
        <span className="field-label">ISBN</span>
        <input
          className="text-input"
          value={form.isbn}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              isbn: event.target.value,
            }))
          }
          placeholder="Optional"
        />
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Published year</span>
        <input
          className="text-input"
          type="number"
          min="1450"
          value={form.published_year}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              published_year: event.target.value,
            }))
          }
          placeholder="2024"
        />
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Total copies</span>
        <input
          className="text-input"
          type="number"
          min="1"
          value={form.total_copies}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              total_copies: event.target.value,
            }))
          }
          required
        />
      </label>

      <label className="field-group field-group--full">
        <span className="field-label">Description</span>
        <textarea
          className="text-area"
          rows={4}
          value={form.description}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              description: event.target.value,
            }))
          }
          placeholder="Optional notes for staff."
        />
      </label>

      <div className="button-row">
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {submitLabel}
        </button>
        {onCancel ? (
          <button className="btn btn-secondary" type="button" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        ) : null}
      </div>
    </form>
  );
}

function MemberEditorForm({
  form,
  setForm,
  onSubmit,
  submitLabel,
  busy,
  onCancel,
}: {
  form: MemberFormState;
  setForm: FormStateSetter<MemberFormState>;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>;
  submitLabel: string;
  busy: boolean;
  onCancel?: () => void;
}) {
  return (
    <form className="form-grid" onSubmit={onSubmit}>
      <label className="field-group field-group--compact">
        <span className="field-label">First name</span>
        <input
          className="text-input"
          value={form.first_name}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              first_name: event.target.value,
            }))
          }
          required
        />
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Last name</span>
        <input
          className="text-input"
          value={form.last_name}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              last_name: event.target.value,
            }))
          }
          required
        />
      </label>

      <label className="field-group field-group--full">
        <span className="field-label">Email</span>
        <input
          className="text-input"
          type="email"
          value={form.email}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              email: event.target.value,
            }))
          }
          required
        />
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Phone</span>
        <input
          className="text-input"
          value={form.phone}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              phone: event.target.value,
            }))
          }
          placeholder="Optional"
        />
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Status</span>
        <span className="checkbox-row">
          <input
            checked={form.is_active}
            onChange={(event) =>
              setForm((current) => ({
                ...current,
                is_active: event.target.checked,
              }))
            }
            type="checkbox"
          />
          <span>{form.is_active ? "Active" : "Inactive"}</span>
        </span>
      </label>

      <label className="field-group field-group--full">
        <span className="field-label">Address</span>
        <textarea
          className="text-area"
          rows={3}
          value={form.address}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              address: event.target.value,
            }))
          }
          placeholder="Optional mailing address"
        />
      </label>

      <div className="button-row">
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {submitLabel}
        </button>
        {onCancel ? (
          <button className="btn btn-secondary" type="button" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        ) : null}
      </div>
    </form>
  );
}

function BorrowEditorForm({
  form,
  setForm,
  onSubmit,
  submitLabel,
  busy,
  availableBooks,
  activeMembers,
  onCancel,
}: {
  form: BorrowFormState;
  setForm: FormStateSetter<BorrowFormState>;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>;
  submitLabel: string;
  busy: boolean;
  availableBooks: Book[];
  activeMembers: Member[];
  onCancel?: () => void;
}) {
  return (
    <form className="form-grid" onSubmit={onSubmit}>
      <label className="field-group">
        <span className="field-label">Book</span>
        <select
          className="text-input"
          value={form.book_id}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              book_id: event.target.value,
            }))
          }
          required
        >
          <option value="">Choose a book</option>
          {availableBooks.map((book) => (
            <option key={book.id} value={book.id}>
              {book.title} ({book.available_copies} available)
            </option>
          ))}
        </select>
      </label>

      <label className="field-group">
        <span className="field-label">Member</span>
        <select
          className="text-input"
          value={form.member_id}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              member_id: event.target.value,
            }))
          }
          required
        >
          <option value="">Choose a member</option>
          {activeMembers.map((member) => (
            <option key={member.id} value={member.id}>
              {member.display_name}
            </option>
          ))}
        </select>
      </label>

      <label className="field-group field-group--compact">
        <span className="field-label">Due date</span>
        <input
          className="text-input"
          type="date"
          value={form.due_at}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              due_at: event.target.value,
            }))
          }
        />
      </label>

      <label className="field-group field-group--full">
        <span className="field-label">Notes</span>
        <textarea
          className="text-area"
          rows={3}
          value={form.notes}
          onChange={(event) =>
            setForm((current) => ({
              ...current,
              notes: event.target.value,
            }))
          }
          placeholder="Optional desk note"
        />
      </label>

      <div className="button-row">
        <button
          className="btn btn-primary"
          type="submit"
          disabled={busy || availableBooks.length === 0 || activeMembers.length === 0}
        >
          {submitLabel}
        </button>
        {onCancel ? (
          <button className="btn btn-secondary" type="button" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        ) : null}
      </div>
    </form>
  );
}

function EditModal({
  eyebrow,
  title,
  description,
  onClose,
  closeDisabled = false,
  children,
}: {
  eyebrow: string;
  title: string;
  description: string;
  onClose: () => void;
  closeDisabled?: boolean;
  children: ReactNode;
}) {
  return (
    <div className="modal-overlay" role="presentation" onClick={closeDisabled ? undefined : onClose}>
      <section
        className="modal-shell"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <button
          className="btn btn-ghost modal-close"
          type="button"
          onClick={onClose}
          disabled={closeDisabled}
        >
          Close
        </button>
        <div className="section-header modal-header">
          <p className="eyebrow">{eyebrow}</p>
          <h2 className="section-title">{title}</h2>
          <p className="section-copy">{description}</p>
        </div>
        <div className="section-body">{children}</div>
      </section>
    </div>
  );
}

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<DashboardTab>("stats");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [booksPage, setBooksPage] = useState<PaginatedResponse<Book> | null>(null);
  const [membersPage, setMembersPage] = useState<PaginatedResponse<Member> | null>(null);
  const [activeLoansPage, setActiveLoansPage] =
    useState<PaginatedResponse<Loan> | null>(null);
  const [recentLoansPage, setRecentLoansPage] =
    useState<PaginatedResponse<Loan> | null>(null);
  const [borrowableBooksPage, setBorrowableBooksPage] =
    useState<PaginatedResponse<Book> | null>(null);
  const [borrowableMembersPage, setBorrowableMembersPage] =
    useState<PaginatedResponse<Member> | null>(null);
  const [bookForm, setBookForm] = useState<BookFormState>(emptyBookForm);
  const [memberForm, setMemberForm] = useState<MemberFormState>(emptyMemberForm);
  const [borrowForm, setBorrowForm] = useState<BorrowFormState>(emptyBorrowForm);
  const [borrowingBook, setBorrowingBook] = useState(false);
  const [creatingBook, setCreatingBook] = useState(false);
  const [creatingMember, setCreatingMember] = useState(false);
  const [editingBookId, setEditingBookId] = useState<number | null>(null);
  const [editingMemberId, setEditingMemberId] = useState<number | null>(null);
  const [banner, setBanner] = useState<BannerState>(null);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const books = booksPage?.items ?? [];
  const members = membersPage?.items ?? [];
  const activeLoans = activeLoansPage?.items ?? [];
  const recentLoans = recentLoansPage?.items ?? [];
  const availableBooks = useMemo(() => borrowableBooksPage?.items ?? [], [borrowableBooksPage]);
  const activeMembers = useMemo(
    () => borrowableMembersPage?.items ?? [],
    [borrowableMembersPage],
  );
  const bookPreviewSummary = getPreviewSummary(booksPage, "books");
  const memberPreviewSummary = getPreviewSummary(membersPage, "members");
  const activeLoanPreviewSummary = getPreviewSummary(activeLoansPage, "active loans");
  const loanHistoryPreviewSummary = getPreviewSummary(recentLoansPage, "loan history entries");
  const borrowOptionSummary =
    borrowableBooksPage?.has_more || borrowableMembersPage?.has_more
      ? `Borrow options are capped to the first ${BORROW_OPTION_LIMIT} available books and active members for faster dashboard loads.`
      : null;
  const borrowAvailabilityNote =
    availableBooks.length === 0
      ? "No available books are ready to borrow right now."
      : activeMembers.length === 0
        ? "No active members are currently eligible to borrow."
        : borrowOptionSummary;
  const bookDialogMode = editingBookId !== null ? "edit" : creatingBook ? "create" : null;
  const memberDialogMode = editingMemberId !== null ? "edit" : creatingMember ? "create" : null;
  const borrowDialogOpen = borrowingBook;
  const bookDialogOpen = bookDialogMode !== null;
  const memberDialogOpen = memberDialogMode !== null;
  const dialogOpen = bookDialogOpen || memberDialogOpen || borrowDialogOpen;
  const activeTabMeta = dashboardTabs.find((tab) => tab.key === activeTab) ?? dashboardTabs[0];

  useEffect(() => {
    void loadDashboard();
  }, []);

  useEffect(() => {
    if (!dialogOpen) {
      return;
    }

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") {
        return;
      }

      if (bookDialogOpen && busyKey !== "book-form") {
        resetBookForm();
        return;
      }

      if (memberDialogOpen && busyKey !== "member-form") {
        resetMemberForm();
        return;
      }

      if (borrowDialogOpen && busyKey !== "borrow-form") {
        resetBorrowForm();
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [bookDialogOpen, memberDialogOpen, borrowDialogOpen, dialogOpen, busyKey]);

  async function loadDashboard() {
    setLoading(true);
    try {
      const [
        nextSummary,
        nextBooks,
        nextMembers,
        nextActiveLoans,
        nextRecentLoans,
        nextBorrowableBooks,
        nextBorrowableMembers,
      ] = await Promise.all([
        getSummary(),
        listBooks({ limit: BOOK_PREVIEW_LIMIT }),
        listMembers({ limit: MEMBER_PREVIEW_LIMIT }),
        listLoans({ activeOnly: true, limit: ACTIVE_LOAN_LIMIT }),
        listLoans({ limit: LOAN_HISTORY_LIMIT }),
        listBooks({ availableOnly: true, limit: BORROW_OPTION_LIMIT }),
        listMembers({ activeOnly: true, limit: BORROW_OPTION_LIMIT }),
      ]);

      setSummary(nextSummary);
      setBooksPage(nextBooks);
      setMembersPage(nextMembers);
      setActiveLoansPage(nextActiveLoans);
      setRecentLoansPage(nextRecentLoans);
      setBorrowableBooksPage(nextBorrowableBooks);
      setBorrowableMembersPage(nextBorrowableMembers);
    } catch (error) {
      setBanner({ kind: "error", text: getErrorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  function resetBookForm() {
    setBookForm(emptyBookForm);
    setCreatingBook(false);
    setEditingBookId(null);
  }

  function resetMemberForm() {
    setMemberForm(emptyMemberForm);
    setCreatingMember(false);
    setEditingMemberId(null);
  }

  function resetBorrowForm() {
    setBorrowForm(emptyBorrowForm);
    setBorrowingBook(false);
  }

  function closeBookEditor() {
    if (busyKey === "book-form") {
      return;
    }
    resetBookForm();
  }

  function closeMemberEditor() {
    if (busyKey === "member-form") {
      return;
    }
    resetMemberForm();
  }

  function closeBorrowEditor() {
    if (busyKey === "borrow-form") {
      return;
    }
    resetBorrowForm();
  }

  function beginBookCreate() {
    if (memberDialogOpen) {
      resetMemberForm();
    }
    if (borrowDialogOpen) {
      resetBorrowForm();
    }
    setBanner(null);
    setBookForm(emptyBookForm);
    setEditingBookId(null);
    setCreatingBook(true);
  }

  function beginMemberCreate() {
    if (bookDialogOpen) {
      resetBookForm();
    }
    if (borrowDialogOpen) {
      resetBorrowForm();
    }
    setBanner(null);
    setMemberForm(emptyMemberForm);
    setEditingMemberId(null);
    setCreatingMember(true);
  }

  function beginBorrowCreate() {
    if (bookDialogOpen) {
      resetBookForm();
    }
    if (memberDialogOpen) {
      resetMemberForm();
    }
    setBanner(null);
    setActiveTab("stats");
    setBorrowForm(emptyBorrowForm);
    setBorrowingBook(true);
  }

  async function handleBookSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusyKey("book-form");
    setBanner(null);

    const payload: BookPayload = {
      title: bookForm.title,
      author: bookForm.author,
      isbn: bookForm.isbn || null,
      description: bookForm.description || null,
      total_copies: Number(bookForm.total_copies),
    };

    if (bookForm.published_year) {
      payload.published_year = Number(bookForm.published_year);
    }

    try {
      if (editingBookId === null) {
        await createBook(payload);
        setBanner({ kind: "success", text: "Book created." });
      } else {
        await updateBookRecord(editingBookId, payload);
        setBanner({ kind: "success", text: "Book updated." });
      }
      setActiveTab("books");
      resetBookForm();
      await loadDashboard();
    } catch (error) {
      setBanner({ kind: "error", text: getErrorMessage(error) });
    } finally {
      setBusyKey(null);
    }
  }

  async function handleMemberSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusyKey("member-form");
    setBanner(null);

    const payload: MemberPayload = {
      first_name: memberForm.first_name,
      last_name: memberForm.last_name,
      email: memberForm.email,
      phone: memberForm.phone || null,
      address: memberForm.address || null,
      is_active: memberForm.is_active,
    };

    try {
      if (editingMemberId === null) {
        await createMember(payload);
        setBanner({ kind: "success", text: "Member created." });
      } else {
        await updateMemberRecord(editingMemberId, payload);
        setBanner({ kind: "success", text: "Member updated." });
      }
      setActiveTab("members");
      resetMemberForm();
      await loadDashboard();
    } catch (error) {
      setBanner({ kind: "error", text: getErrorMessage(error) });
    } finally {
      setBusyKey(null);
    }
  }

  async function handleBorrowSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusyKey("borrow-form");
    setBanner(null);

    try {
      await borrowBook({
        book_id: Number(borrowForm.book_id),
        member_id: Number(borrowForm.member_id),
        due_at: borrowForm.due_at
          ? `${borrowForm.due_at}T17:00:00`
          : undefined,
        notes: borrowForm.notes || undefined,
      });

      setActiveTab("stats");
      resetBorrowForm();
      setBanner({ kind: "success", text: "Loan recorded." });
      await loadDashboard();
    } catch (error) {
      setBanner({ kind: "error", text: getErrorMessage(error) });
    } finally {
      setBusyKey(null);
    }
  }

  async function handleReturn(loanId: number) {
    setBusyKey(`return-${loanId}`);
    setBanner(null);

    try {
      await returnBook(loanId);
      setBanner({ kind: "success", text: "Book returned." });
      await loadDashboard();
    } catch (error) {
      setBanner({ kind: "error", text: getErrorMessage(error) });
    } finally {
      setBusyKey(null);
    }
  }

  function beginBookEdit(book: Book) {
    if (memberDialogOpen) {
      resetMemberForm();
    }
    if (borrowDialogOpen) {
      resetBorrowForm();
    }
    setBanner(null);
    setActiveTab("books");
    setCreatingBook(false);
    setEditingBookId(book.id);
    setBookForm({
      title: book.title,
      author: book.author,
      isbn: book.isbn ?? "",
      description: book.description ?? "",
      published_year: book.published_year ? String(book.published_year) : "",
      total_copies: String(book.total_copies),
    });
  }

  function beginMemberEdit(member: Member) {
    if (bookDialogOpen) {
      resetBookForm();
    }
    if (borrowDialogOpen) {
      resetBorrowForm();
    }
    setBanner(null);
    setActiveTab("members");
    setCreatingMember(false);
    setEditingMemberId(member.id);
    setMemberForm({
      first_name: member.first_name,
      last_name: member.last_name,
      email: member.email,
      phone: member.phone ?? "",
      address: member.address ?? "",
      is_active: member.is_active,
    });
  }

  const stats = [
    {
      label: "Catalog titles",
      value: summary?.books_total ?? 0,
      accent: "forest",
    },
    {
      label: "Registered members",
      value: summary?.members_total ?? 0,
      accent: "amber",
    },
    {
      label: "Books checked out",
      value: summary?.checked_out_copies ?? 0,
      accent: "ink",
    },
    {
      label: "Overdue loans",
      value: summary?.overdue_loans_total ?? 0,
      accent: "ruby",
    },
  ];

  return (
    <main className="page-shell">
      <section className="hero-card">
        <div className="hero-copy-block">
          <p className="eyebrow">Neighborhood Library Service</p>
          <h1 className="hero-title">A circulation desk built for small-library pace.</h1>
          <p className="hero-copy">
            Keep the catalog tidy, register new patrons, and manage borrowing in one
            place without spreadsheet drift.
          </p>
        </div>
        <div className="hero-controls">
          <div className="tab-well">
            <p className="eyebrow">Tabs</p>
            <div
              className="tab-strip"
              role="tablist"
              aria-label="Library dashboard sections"
            >
              {dashboardTabs.map((tab) => (
                <button
                  key={tab.key}
                  id={`dashboard-tab-${tab.key}`}
                  className={`tab-button${activeTab === tab.key ? " tab-button--active" : ""}`}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.key}
                  aria-controls={`dashboard-panel-${tab.key}`}
                  tabIndex={activeTab === tab.key ? 0 : -1}
                  onClick={() => setActiveTab(tab.key)}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <p className="section-copy tab-copy">{activeTabMeta.description}</p>
          </div>

          <div className="menu-well">
            <p className="eyebrow">Menu</p>
            <h2 className="menu-title">Quick actions</h2>
            <p className="section-copy">
              Add catalog or member records, or issue a new loan from anywhere in the dashboard.
            </p>
            <div className="menu-actions">
              <button
                className="btn btn-primary"
                type="button"
                onClick={beginBookCreate}
                disabled={dialogOpen}
              >
                Add a new book
              </button>
              <button
                className="btn btn-secondary"
                type="button"
                onClick={beginMemberCreate}
                disabled={dialogOpen}
              >
                Register a member
              </button>
              <button
                className="btn btn-ghost"
                type="button"
                onClick={beginBorrowCreate}
                disabled={dialogOpen}
              >
                Borrow a book
              </button>
            </div>
            {dialogOpen ? (
              <p className="detail-line action-note">
                Close the current dialog before starting another menu action.
              </p>
            ) : null}
          </div>
        </div>
      </section>

      {banner ? (
        <section
          className={`banner banner--${banner.kind}`}
          aria-live="polite"
        >
          {banner.text}
        </section>
      ) : null}

      {activeTab === "stats" ? (
        <section
          className="tab-panel-stack"
          id="dashboard-panel-stats"
          role="tabpanel"
          aria-labelledby="dashboard-tab-stats"
        >
          <SectionCard
            eyebrow="Stats"
            title="Library overview"
            description="Snapshot metrics for the catalog and the live circulation desk."
          >
            <div className="summary-grid">
              {stats.map((stat) => (
                <article
                  key={stat.label}
                  className={`stat-card stat-card--${stat.accent}`}
                >
                  <p className="stat-label">{stat.label}</p>
                  <strong className="stat-value">{stat.value}</strong>
                </article>
              ))}
            </div>
            <p className="detail-line stat-footnote">
              {loading && summary === null
                ? "Loading current circulation totals…"
                : `${summary?.available_copies ?? 0} copies available out of ${summary?.total_copies ?? 0}, with ${summary?.active_loans_total ?? 0} active loans right now.`}
            </p>
          </SectionCard>

          <SectionCard
            eyebrow="Desk View"
            title="Active loans"
            description="Use the menu to record a new loan, then return books directly from the current circulation list."
          >
            {loading ? (
              <p className="empty-state">Loading active loans…</p>
            ) : activeLoans.length === 0 ? (
              <p className="empty-state">Nothing is checked out right now.</p>
            ) : (
              <>
                {activeLoanPreviewSummary ? (
                  <p className="detail-line">{activeLoanPreviewSummary}</p>
                ) : null}
                <div className="record-list">
                  {activeLoans.map((loan) => (
                    <article key={loan.id} className="record-item">
                      <div className="record-main">
                        <div>
                          <h3>{loan.book.title}</h3>
                          <p className="meta">
                            {loan.member.display_name} • due {formatDate(loan.due_at)}
                          </p>
                        </div>
                        <div className="pill-row">
                          <span
                            className={`pill ${loan.is_overdue ? "pill--overdue" : "pill--active"}`}
                          >
                            {loan.is_overdue ? "Overdue" : "Checked out"}
                          </span>
                          <button
                            className="btn btn-secondary"
                            type="button"
                            onClick={() => void handleReturn(loan.id)}
                            disabled={busyKey === `return-${loan.id}`}
                          >
                            Return
                          </button>
                        </div>
                      </div>
                      {loan.notes ? <p className="note-text">{loan.notes}</p> : null}
                    </article>
                  ))}
                </div>
              </>
            )}
          </SectionCard>
        </section>
      ) : null}

      {activeTab === "books" ? (
        <section
          className="tab-panel"
          id="dashboard-panel-books"
          role="tabpanel"
          aria-labelledby="dashboard-tab-books"
        >
          <SectionCard
            eyebrow="Catalog Snapshot"
            title="Books on the shelf"
            description="Tap edit to adjust metadata or copy counts."
          >
            {loading ? (
              <p className="empty-state">Loading books…</p>
            ) : books.length === 0 ? (
              <p className="empty-state">No books yet. Add one from the menu.</p>
            ) : (
              <>
                {bookPreviewSummary ? (
                  <p className="detail-line">{bookPreviewSummary}</p>
                ) : null}
                <div className="record-list">
                  {books.map((book) => (
                    <article key={book.id} className="record-item">
                      <div className="record-main">
                        <div>
                          <h3>{book.title}</h3>
                          <p className="meta">
                            {book.author}
                            {book.published_year ? ` • ${book.published_year}` : ""}
                          </p>
                        </div>
                        <button
                          className="btn btn-ghost"
                          type="button"
                          onClick={() => beginBookEdit(book)}
                        >
                          Edit
                        </button>
                      </div>
                      <p className="detail-line">
                        {book.available_copies} of {book.total_copies} copies available
                      </p>
                      {book.description ? (
                        <p className="note-text">{book.description}</p>
                      ) : null}
                    </article>
                  ))}
                </div>
              </>
            )}
          </SectionCard>
        </section>
      ) : null}

      {activeTab === "members" ? (
        <section
          className="tab-panel"
          id="dashboard-panel-members"
          role="tabpanel"
          aria-labelledby="dashboard-tab-members"
        >
          <SectionCard
            eyebrow="Member List"
            title="Registered library members"
            description="Edit contact details or mark accounts inactive when needed."
          >
            {loading ? (
              <p className="empty-state">Loading members…</p>
            ) : members.length === 0 ? (
              <p className="empty-state">No members yet. Register the first patron from the menu.</p>
            ) : (
              <>
                {memberPreviewSummary ? (
                  <p className="detail-line">{memberPreviewSummary}</p>
                ) : null}
                <div className="record-list">
                  {members.map((member) => (
                    <article key={member.id} className="record-item">
                      <div className="record-main">
                        <div>
                          <h3>{member.display_name}</h3>
                          <p className="meta">{member.email}</p>
                        </div>
                        <div className="pill-row">
                          <span
                            className={`pill ${member.is_active ? "pill--active" : "pill--muted"}`}
                          >
                            {member.is_active ? "Active" : "Inactive"}
                          </span>
                          <button
                            className="btn btn-ghost"
                            type="button"
                            onClick={() => beginMemberEdit(member)}
                          >
                            Edit
                          </button>
                        </div>
                      </div>
                      {member.phone ? <p className="detail-line">{member.phone}</p> : null}
                      {member.address ? <p className="note-text">{member.address}</p> : null}
                    </article>
                  ))}
                </div>
              </>
            )}
          </SectionCard>
        </section>
      ) : null}

      {activeTab === "history" ? (
        <section
          className="tab-panel"
          id="dashboard-panel-history"
          role="tabpanel"
          aria-labelledby="dashboard-tab-history"
        >
          <SectionCard
            eyebrow="Recent Activity"
            title="Loan history"
            description="The most recent lending activity across the library."
          >
            {loading ? (
              <p className="empty-state">Loading recent history…</p>
            ) : recentLoans.length === 0 ? (
              <p className="empty-state">Borrow and return activity will appear here.</p>
            ) : (
              <>
                {loanHistoryPreviewSummary ? (
                  <p className="detail-line">{loanHistoryPreviewSummary}</p>
                ) : null}
                <div className="table-wrap">
                  <table className="activity-table">
                    <thead>
                      <tr>
                        <th>Book</th>
                        <th>Member</th>
                        <th>Borrowed</th>
                        <th>Due</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recentLoans.map((loan) => (
                        <tr key={loan.id}>
                          <td>{loan.book.title}</td>
                          <td>{loan.member.display_name}</td>
                          <td>{formatDateTime(loan.borrowed_at)}</td>
                          <td>{formatDate(loan.due_at)}</td>
                          <td>
                            {loan.returned_at
                              ? `Returned ${formatDateTime(loan.returned_at)}`
                              : loan.is_overdue
                                ? "Overdue"
                                : "Checked out"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </SectionCard>
        </section>
      ) : null}

      {bookDialogOpen ? (
        <EditModal
          eyebrow="Catalog"
          title={bookDialogMode === "create" ? "Add a new book" : "Edit book details"}
          description={
            bookDialogMode === "create"
              ? "Capture title metadata, shelf notes, and copy counts in one focused form."
              : "Update title metadata or adjust copy counts without losing your place."
          }
          onClose={closeBookEditor}
          closeDisabled={busyKey === "book-form"}
        >
          <BookEditorForm
            form={bookForm}
            setForm={setBookForm}
            onSubmit={handleBookSubmit}
            submitLabel={bookDialogMode === "create" ? "Save Book" : "Update Book"}
            busy={busyKey === "book-form"}
            onCancel={closeBookEditor}
          />
        </EditModal>
      ) : null}

      {memberDialogOpen ? (
        <EditModal
          eyebrow="Members"
          title={memberDialogMode === "create" ? "Register a member" : "Edit member details"}
          description={
            memberDialogMode === "create"
              ? "Add a patron record with contact details and starting account status."
              : "Refresh contact info or change account status from a focused dialog."
          }
          onClose={closeMemberEditor}
          closeDisabled={busyKey === "member-form"}
        >
          <MemberEditorForm
            form={memberForm}
            setForm={setMemberForm}
            onSubmit={handleMemberSubmit}
            submitLabel={memberDialogMode === "create" ? "Save Member" : "Update Member"}
            busy={busyKey === "member-form"}
            onCancel={closeMemberEditor}
          />
        </EditModal>
      ) : null}

      {borrowDialogOpen ? (
        <EditModal
          eyebrow="Circulation"
          title="Borrow a book"
          description="Choose an available title, assign it to an active member, and capture any desk note."
          onClose={closeBorrowEditor}
          closeDisabled={busyKey === "borrow-form"}
        >
          {borrowAvailabilityNote ? (
            <p className="detail-line">{borrowAvailabilityNote}</p>
          ) : null}
          <BorrowEditorForm
            form={borrowForm}
            setForm={setBorrowForm}
            onSubmit={handleBorrowSubmit}
            submitLabel="Record Borrow"
            busy={busyKey === "borrow-form"}
            availableBooks={availableBooks}
            activeMembers={activeMembers}
            onCancel={closeBorrowEditor}
          />
        </EditModal>
      ) : null}
    </main>
  );
}
