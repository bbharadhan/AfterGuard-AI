# AfterGuard AI

AfterGuard AI is a personal digital incident response assistant for suspected account compromise, suspicious application installation, and unauthorized financial transactions. It helps users organize incident details, find relevant official guidance, and track recovery steps. It does not perform account recovery, device scanning, transaction reversal, or complaint submission.

## Project status

The local MVP includes account sessions, incident intake for account compromise, suspicious applications, unauthorized transactions, spam calls, and spam/threatening messages; curated recovery guidance and progress tracking; evidence organization; and optional provider-backed AI assistance with typed or browser-transcribed questions. It does not recover accounts, scan devices, reverse transactions, or submit complaints.

## Prerequisites

- Node.js 20.19+ (Node.js 24.21.0 was available when this workspace was inspected)
- npm
- Python 3.13 recommended for the project virtual environment (Python 3.14.6 is currently installed; use it only after validating dependencies)
- PostgreSQL 18, either installed locally or via Docker Compose

## Local development

1. Copy `.env.example` to `.env`, set a private `POSTGRES_PASSWORD`, and use the same password in `DATABASE_URL`. The example enables self-registration for local development only.
2. Start PostgreSQL with `docker compose up -d db`, or start your local PostgreSQL 18 server. The database must be running before the API is ready.
3. Install frontend dependencies in `frontend/` with `npm install`, run its tests with `npm test`, and start Vite with `npm run dev`.
4. In `backend/`, create a virtual environment and install the project with `uv sync --extra test` (or install the project and test extra with pip). Run migrations with `alembic upgrade head`, then start the FastAPI app with `uvicorn app.main:app --reload`.

The backend exposes `/api/v1/health` for process liveness and `/api/v1/ready` for database readiness. The readiness endpoint returns a service-not-ready error when `DATABASE_URL` is missing or PostgreSQL is unavailable. Authenticated incident endpoints are documented in [API contracts](docs/api.md).

Run backend unit/API tests from `backend/` with `python -m pytest`. The PostgreSQL lifecycle test is skipped unless `TEST_DATABASE_URL` targets an isolated loopback database whose name ends in `_test`; apply migrations to that test database first.

Development self-registration and login accept loopback requests only. Production registration is disabled. The local login and AI request limits are in-memory and are not sufficient for a public or multi-worker deployment; shared rate limiting, email verification, and account recovery are still needed before opening the service publicly. Do not expose the development server to a network.

## Documentation

- [Architecture](docs/architecture.md)
- [Security notes](docs/security.md)
