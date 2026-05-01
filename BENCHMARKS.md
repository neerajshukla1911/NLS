# Benchmark Snapshot

This file captures a local performance snapshot for Neighborhood Library Service as of May 1, 2026.

These numbers are a reference point, not a hard SLA. They depend on local hardware, Docker/PostgreSQL settings, worker count, dataset size, and benchmark profile.

## Benchmark setup

- Host: local ARM64 macOS machine
- Runtime: Python `3.10.18`
- Database: PostgreSQL `16.13` in Docker
- App server: `uvicorn` with `1` worker
- Benchmark tool: ApacheBench (`ab`)
- Benchmark database: isolated `nls_loadbench`
- Dataset:
  - `10,001` books
  - `10,001` members
  - `10,000` loans

In the load profiles below, `c=<n>` means ApacheBench concurrency level: up to `<n>` requests in flight at once. It is not a direct one-to-one measure of real end users.

## Current snapshot

These measurements were taken after adding connection pool tuning, paginated collection endpoints, and lighter dashboard loading defaults.

| Endpoint | Load profile | Result |
| --- | --- | --- |
| `GET /health` | `5000 req`, `c=50` | `905.26 req/s`, p95 `73 ms`, `0` failures |
| `GET /health` | `1000 req`, `c=75` | `881.85 req/s`, p95 `106 ms`, `0` failures |
| `GET /api/books/1` | `2000 req`, `c=50` | `758.15 req/s`, p95 `85 ms`, `0` failures |
| `GET /api/summary` | `1000 req`, `c=50` | `452.95 req/s`, p95 `139 ms`, `0` failures |
| `GET /api/books` | `1000 req`, `c=50` | `456.32 req/s`, p95 `137 ms`, `0` failures |
| `GET /api/loans?active_only=true` | `500 req`, `c=20` | `161.25 req/s`, p95 `164 ms`, `0` failures |
| `GET /api/loans?limit=100` | `500 req`, `c=20` | `96.49 req/s`, p95 `270 ms`, `0` failures |
| `POST /api/loans/borrow` | `1000 req`, `c=50` | `247.56 req/s`, p95 `232 ms`, `0` failures |

## Change summary

Compared with the earlier baseline before the tuning pass:

- `GET /health` at `c=50` improved from about `720 req/s` to about `905 req/s`.
- `GET /health` at `c=75` improved from a failure-heavy run (`70` failed requests) to a stable run with `0` failures.
- `GET /api/summary` at `c=50` improved from about `371 req/s` to about `453 req/s`.
- `GET /api/books` changed the most because the default route is now paginated. The old unbounded default returned about `2.66 MB` per response and managed about `7.4 req/s` in the test; the new default returns a bounded page and reached about `456 req/s`.
- `POST /api/loans/borrow` improved from about `234 req/s` to about `248 req/s`, with materially lower tail latency.

## Important caveats

- The current default `GET /api/books`, `GET /api/members`, and `GET /api/loans` behavior is paginated, so newer numbers are not directly comparable to the original unbounded collection endpoints.
- Borrow and return traffic still serialize on row-level locks for hot records, so write-heavy contention on the same book/member pair is still expected to flatten throughput before read-heavy routes do.
- Multi-worker deployment, external Postgres tuning, and search-driven UI fetches would likely move these numbers further.

## Commands used

```bash
ab -n 5000 -c 50 http://127.0.0.1:8001/health
ab -n 1000 -c 75 -s 30 http://127.0.0.1:8001/health
ab -n 2000 -c 50 http://127.0.0.1:8001/api/books/1
ab -n 1000 -c 50 http://127.0.0.1:8001/api/summary
ab -n 1000 -c 50 http://127.0.0.1:8001/api/books
ab -n 500 -c 20 'http://127.0.0.1:8001/api/loans?active_only=true'
ab -n 500 -c 20 'http://127.0.0.1:8001/api/loans?limit=100'
ab -n 1000 -c 50 -p /tmp/nls-borrow.json -T application/json http://127.0.0.1:8001/api/loans/borrow
```

## Suggested use

Use this file as a regression reference after backend changes. If query shape, pagination defaults, worker count, or DB settings change, refresh this snapshot rather than treating the old numbers as authoritative.
