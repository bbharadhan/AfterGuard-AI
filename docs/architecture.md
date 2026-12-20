# Architecture

## Current direction

AfterGuard AI starts as a modular monolith: a single FastAPI deployment and PostgreSQL database, with frontend code maintained as a separate React/Vite application. This keeps deployment and local development practical for a solo developer while establishing ownership boundaries inside the backend.

The browser communicates with the backend through versioned JSON endpoints under `/api/v1`. FastAPI's OpenAPI schema is the source for future generated JavaScript API types or validation artifacts; contracts should not be independently redefined in multiple places. Process liveness (`/api/v1/health`) is separate from dependency readiness (`/api/v1/ready`).

## Backend module boundaries

- `api/v1`: HTTP routing, request/response validation, and API versioning. Routes delegate to domain services.
- `accounts`: account registration/login, password hashing, opaque server-side sessions, and request authentication.
- `incidents`: typed incident intake, owner-scoped reads, and updates.
- `guidance`: curated official source catalog, review metadata, prioritized user actions, and persisted progress. It records user-reported progress; it does not execute external actions. This stays one module in the modular monolith and can be separated if future product scale or ownership warrants it.
- `evidence`: owner-scoped evidence metadata, allowlisted upload validation, and a private storage adapter. The local filesystem adapter is used for the MVP; a future S3-compatible adapter can implement the same storage boundary without changing incident workflows.
- `ai`: provider interface, privacy-bounded context construction, the OpenAI-compatible adapter, and validation of generated structured assistance. AI selects only from the source-linked recovery catalogue and its outputs are not persisted.
- `persistence`: SQLAlchemy models, database connection/session management, and migrations.
- `core`: environment settings, logging, errors, and shared security concerns.

Modules should expose application operations and avoid reaching into each other's persistence internals. Incident queries always include the authenticated account ID. Separate deployments should be considered only when measured scaling, operational isolation, or team ownership justifies them.

## Frontend boundaries

The React app uses JavaScript and is organized by user workflow under `src/features`. Shared routing, API access, and common UI pieces live under `src/app`, `src/api`, and `src/components`. Forms must validate at the client for usability, while the backend remains authoritative for validation and authorization.

## Data and AI flow

Incident data is validated and persisted by the backend. Current recovery actions are selected from a curated, versioned catalogue and include source URL, scope, and review date. Optional AI assistance receives only consented structured intake and recovery status; it may summarize, explain possible exposure, and select from the curated actions. Server validation supplies exposure labels and action sources. Provider credentials and provider-specific SDKs stay behind the AI adapter boundary.

The current local authentication uses Argon2 password hashes and opaque random session and CSRF values. Password hashes use Argon2id; the random session and CSRF tokens are stored only as SHA-256 digests in PostgreSQL. The session cookie is HTTP-only; the CSRF token is available to the same-site frontend and required in a request header for writes. Local self-registration and login are limited to development and loopback requests. Production account creation stays disabled until verification and abuse controls are implemented.

## Future extraction

The API and internal module interfaces provide potential extraction points. If a module later becomes a separate service, its data ownership and stable API can be introduced then; the initial application should not add network calls between modules or distributed infrastructure preemptively.
