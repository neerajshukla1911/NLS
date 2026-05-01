# Neighborhood Library Service

Neighborhood Library Service is a take-home implementation for managing books, members, and lending operations for a small library. The stack uses:

- Python + FastAPI for the REST API
- PostgreSQL for persistence
- React with Next.js for a minimal staff-facing frontend

## What is included

- CRUD for books and members
- Borrow and return operations with validation
- Loan listing, including member-specific and overdue views
- Copy tracking so a book cannot be borrowed when no copies are available
- A minimal Next.js dashboard for staff workflows
- Docker Compose for PostgreSQL
- Optional SQL schema and sample data scripts in [`db/`](./db)

## Project structure

```text
NLS/
├── BENCHMARKS.md
├── backend/
│   ├── alembic/
│   ├── app/
│   ├── requirements.txt
│   └── tests/
├── db/
│   ├── schema.sql
│   └── sample-data.sql
├── frontend/
└── docker-compose.yml
```

## Database design

### `books`

- Stores catalog metadata such as title, author, ISBN, description, and published year.
- Tracks `total_copies` and `available_copies` so circulation can support more than one copy of the same title.

### `members`

- Stores member identity and contact details.
- Includes `is_active` so inactive members cannot borrow books.

### `loans`

- Stores each borrow transaction.
- Links a member to a book with `borrowed_at`, `due_at`, and `returned_at`.
- Active loans are rows where `returned_at IS NULL`.

## API overview

The service uses REST rather than gRPC to keep the take-home focused on domain behavior and easy local setup.

### Books

- `GET /api/books?limit=50&offset=0&available_only=false`
- `POST /api/books`
- `GET /api/books/{book_id}`
- `PUT /api/books/{book_id}`

### Members

- `GET /api/members?limit=50&offset=0&active_only=false`
- `POST /api/members`
- `GET /api/members/{member_id}`
- `PUT /api/members/{member_id}`
- `GET /api/members/{member_id}/loans?active_only=true&limit=50&offset=0`

### Loans

- `GET /api/loans?active_only=false&overdue_only=false&limit=50&offset=0`
- `POST /api/loans/borrow`
- `POST /api/loans/{loan_id}/return`

### Summary

- `GET /api/summary`

Collection endpoints now return paginated payloads in the shape:

```json
{
  "items": [],
  "total": 0,
  "limit": 50,
  "offset": 0,
  "has_more": false
}
```

Interactive API docs are available at `http://localhost:8000/docs`.

## Local setup

### 1. Start PostgreSQL

From the project root:

```bash
docker compose up -d db
```

This starts PostgreSQL on `localhost:5432` with:

- database: `neighborhood_library`
- user: `library`
- password: `library`

### 2. Create the Python environment

Create a local virtual environment in the backend directory:

```bash
cd backend
python3.10 -m venv venv
source venv/bin/activate
```

Then install backend dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure backend environment variables

```bash
cp backend/.env.example backend/.env
```

The defaults already point at the local Docker PostgreSQL instance.

The backend also supports pool and pagination tuning via:

- `DB_POOL_SIZE`
- `DB_MAX_OVERFLOW`
- `DB_POOL_TIMEOUT`
- `DEFAULT_PAGE_SIZE`
- `MAX_PAGE_SIZE`

### 4. Apply database migrations

From the project root:

```bash
make db-migrate
```

This applies all Alembic revisions to the configured database.

If you already have a local database created before Alembic was added, and it already matches the current schema, align it once with:

```bash
make db-stamp
```

### 5. Run the backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

The API starts on `http://localhost:8000`.

For staging and production, keep `AUTO_CREATE_TABLES=false` and run migrations explicitly during deployment.

### 6. Optional: apply SQL scripts manually

If you prefer bootstrap SQL instead of Alembic for a throwaway local database:

```bash
psql postgresql://library:library@localhost:5432/neighborhood_library -f db/schema.sql
psql postgresql://library:library@localhost:5432/neighborhood_library -f db/sample-data.sql
```

Alembic is the source of truth for production schema evolution. The SQL files in [`db/`](./db) are best treated as a bootstrap snapshot/reference.

### 7. Run the frontend

Create the frontend environment file:

```bash
cp frontend/.env.local.example frontend/.env.local
```

Install and start the Next.js app:

```bash
cd frontend
npm install
npm run dev
```

The frontend package targets Node `16.14+` and was verified here with Node `16.17.1`.

The frontend runs at `http://localhost:3000`.

## Quick test flow

1. Create a book with `POST /api/books`.
2. Create a member with `POST /api/members`.
3. Borrow the book with `POST /api/loans/borrow`.
4. Inspect active loans with `GET /api/loans?active_only=true`.
5. Return the book with `POST /api/loans/{loan_id}/return`.

## Sample curl commands

```bash
curl -X POST http://localhost:8000/api/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Dispossessed",
    "author": "Ursula K. Le Guin",
    "isbn": "9780061054884",
    "published_year": 1974,
    "total_copies": 2
  }'
```

```bash
curl -X POST http://localhost:8000/api/members \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Ava",
    "last_name": "Patel",
    "email": "ava.patel@example.com"
  }'
```

```bash
curl -X POST http://localhost:8000/api/loans/borrow \
  -H "Content-Type: application/json" \
  -d '{
    "book_id": 1,
    "member_id": 1
  }'
```

## Tests

After dependencies are installed:

```bash
cd backend
pytest
```

The included tests cover core lending rules such as unavailable books, inactive borrowers, past due dates, duplicate returns, invalid return timestamps, returns restoring copy counts, and preventing copy reductions below active checkouts.

## Python Client Example

A stdlib-only reference client lives in [`backend/examples/api_client.py`](./backend/examples/api_client.py). It wraps every backend endpoint and runs a small end-to-end flow that creates demo data, borrows a book, reads loan history, returns it, and optionally exercises expected failures.

```bash
cd backend
source venv/bin/activate
python backend/examples/api_client.py --base-url http://localhost:8000
python backend/examples/api_client.py --base-url http://localhost:8000 --exercise-errors
```

Use `--exercise-errors` to intentionally trigger a few handled API failures and see how a client can catch them cleanly.

## Common API Error Cases

- Borrowing a title when no copies are left returns `409 Conflict` with `No copies are currently available for this book.` This is the API version of an "already checked out" error for a title with no shelf copies remaining.
- Inactive members cannot borrow books and return `400 Bad Request`.
- Borrow requests with a due date in the past return `400 Bad Request`.
- Members with active loans cannot be deactivated and return `400 Bad Request`.
- Returning the same loan twice returns `400 Bad Request`.
- Returning a book with a timestamp earlier than `borrowed_at` returns `400 Bad Request`.
- Unknown book, member, or loan IDs return `404 Not Found`.
- Duplicate ISBN and duplicate member email writes return `409 Conflict`.
- Validation failures such as blank required fields, invalid email addresses, or far-future publication years return `422 Unprocessable Entity`.

## Performance Reference

A benchmark snapshot for local reference lives in [`BENCHMARKS.md`](./BENCHMARKS.md). It includes the benchmark environment, dataset shape, measured throughput/latency, and a short before/after summary from the tuning pass completed on May 1, 2026.

## Schema Changes

Use Alembic for all production schema changes.

- Create a migration: `make db-revision MESSAGE=add_new_column`
- Apply migrations: `make db-migrate`
- See the current revision: `make db-current`
- Roll back one revision: `make db-downgrade`

Recommended production workflow:

1. Add backward-compatible schema changes in a new migration.
2. Deploy and run `make db-migrate` as a dedicated release step.
3. Roll out application code that uses the new schema.
4. Remove old columns/constraints in a later migration after traffic is fully on the new path.
