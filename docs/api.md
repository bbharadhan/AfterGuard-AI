# API contracts

All endpoints use the `/api/v1` prefix and JSON. FastAPI's OpenAPI document is served at `/openapi.json`.

## Authentication

- `POST /auth/register` creates a development account and starts a session. Self-registration is enabled only when `ALLOW_SELF_REGISTRATION=true`, `APP_ENV=development`, and the request comes from loopback.
- `POST /auth/login` validates email/password and starts a session.
- `GET /auth/me` returns the current account.
- `GET /auth/config` reports whether local self-registration is enabled; it contains no account or secret data.
- `POST /auth/logout` revokes the current session. It requires the CSRF token.

The backend sets an HTTP-only session cookie and a separate same-site CSRF cookie. Write requests must include the configured `Origin`; authenticated writes must also send the CSRF cookie value in the `X-CSRF-Token` header. Passwords are never returned or logged.

Login attempts are limited to 10 per normalized email/client-address pair and 40 per client address in a rolling five-minute window. AI assistance is limited to five requests per account per minute. Rate-limit errors return HTTP 429 with `Retry-After`. Limits are in-memory and apply to a single local process; multi-worker/public deployments need a shared limiter and trusted proxy configuration.

## Incidents

- `POST /incidents` creates an incident for the authenticated account. It requires a CSRF token.
- `GET /incidents?limit=25&offset=0` lists only the authenticated account's incidents.
- `GET /incidents/{incident_id}` reads one incident owned by the authenticated account.
- `PUT /incidents/{incident_id}` replaces an incident's intake details and summary. It requires a CSRF token and only updates incidents owned by the authenticated account.

Every intake includes an incident type, short summary, optional timezone-aware occurrence time, and a type-specific validated details object. Supported types are account compromise, suspicious application, unauthorized transaction, spam/suspicious call, and spam/threatening message. Unknown fields are rejected. Account intake can store an affected email/social handle and copied security-alert text. Transaction intake requires the sending bank/provider name (enter “Not sure” if unknown) and can store the receiving bank/provider name when known. Call/message intake can store sender identifiers and reported text. These fields are sensitive incident data stored in the user's record; do not enter passwords, verification codes, recovery links, account/payment numbers, or payment credentials. Financial intake does not collect transaction amount, merchant, account number, card number, or authentication codes.

## Recovery guidance and progress

- `GET /incidents/{incident_id}/recovery-actions` returns an ordered action plan with source links, source scope, source review date, and the current progress status. It only returns plans for incidents owned by the authenticated account.
- `PATCH /incidents/{incident_id}/recovery-actions/{action_key}` accepts `{"status":"not_started|in_progress|completed|not_applicable"}` and requires CSRF protection. Progress is saved per incident and action; completion time is set only while status is `completed`.
- Action text and source metadata are a curated versioned catalogue in the backend. They are guidance for the user to act on; AfterGuard does not contact providers, alter accounts, scan devices, reverse payments, or file reports.
- Unauthorized transaction actions are ordered: contact the sending bank/provider and obtain an acknowledgement; separately report suspected cyber-enabled financial fraud through India's 1930/cybercrime channels; then consider RBI CMS only as an eligible escalation after approaching the regulated entity. RBI instructions are India-specific; users must verify current eligibility and their provider's process.
- The transaction detail view has a small curated bank contact directory. For mapped banks, it displays the contact email and official complaint page; where an email is not published in the directory, it links to the bank complaint page or RBI bank directory instead of guessing. The Gmail link only opens a compose draft with recipient, subject, and summary prefilled; it never sends the message. The user must verify the address and review the draft, and attach evidence manually.
- Spam actions distinguish commercial communications (telecom provider/1909 via TRAI) from suspected fraud communications (DoT Chakshu), and from completed cybercrime or immediate threats (cybercrime reporting/emergency services). These reporting routes are India-specific.
- Source review dates identify when the catalogue was last checked. They do not guarantee that linked pages or local rules have not changed since.

## Evidence organization

- `GET /incidents/{incident_id}/evidence` lists evidence metadata for an incident owned by the authenticated account.
- `POST /incidents/{incident_id}/evidence` accepts a raw file body (`application/octet-stream`) and requires CSRF protection. Supply URL-encoded `X-Evidence-Filename`, `X-Evidence-Category`, and optional `X-Evidence-Label`/`X-Evidence-Note` headers. Metadata is kept out of the URL to avoid exposure in access logs. Files are limited by `EVIDENCE_MAX_BYTES` (10 MiB by default, 50 MiB maximum).
- `GET /incidents/{incident_id}/evidence/{evidence_id}/download` streams an owner-authorized file as an attachment with `nosniff` and `private, no-store` headers.
- Supported file types are PNG, JPEG, WebP, PDF, UTF-8 TXT, CSV, and EML. Executables, APKs, archives, HTML, and SVG are rejected. File names are metadata only; storage uses a random generated key. The API infers media type from a strict extension/signature allowlist rather than trusting the client header.
- Metadata includes category, label, note, original file name, size, SHA-256 digest, and creation time. Evidence contents are not logged or sent to AI services.
- The local adapter stores files under `.local/evidence` by default, outside static web assets. Set `EVIDENCE_STORAGE_PATH` to use another private directory. This local MVP does not encrypt files itself; protect the host volume and restrict access. Before production, select encrypted managed storage, retention/deletion controls, malware handling, and backup/recovery policies.

## AI assistance

- `GET /ai/config` reports whether an AI provider is configured; it does not reveal the endpoint or credentials.
- `POST /incidents/{incident_id}/assistance` requires authentication, CSRF protection, and `{"consent_to_external_processing":true,"question":"What should I do first?"}`. `question` is optional and limited to 1,000 characters. A request without consent is rejected.
- Provider settings use `AI_PROVIDER=openai_compatible`, `AI_API_BASE_URL`, `AI_API_KEY`, and `AI_MODEL`. The adapter targets the OpenAI-compatible chat completions format; HTTPS is required except for a loopback endpoint in development. If settings are incomplete, assistance is disabled and no fake output is returned.
- The provider receives the incident type, an allowlisted subset of structured observations, occurrence time, current recovery-step states, the optional typed/transcribed question, and the curated candidate action list. Account identifiers, alert/message/call text, bank/provider names, incident summary, free-text notes, app name, evidence metadata, and file contents are excluded. Results are returned to the caller and are not persisted by AfterGuard. Obvious credential values and long payment-number sequences in the question are rejected, but users should still avoid entering sensitive credentials.
- Voice input uses the browser's `SpeechRecognition` API when available, requires a separate consent before listening, and places only the transcript in the question field. Recognition stops after one message or 30 seconds. Browser support is limited; some browsers send audio to a speech service. Audio is not uploaded to AfterGuard. See [MDN's SpeechRecognition privacy and compatibility notes](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition).
- Model output is validated. Suggested actions must match the existing incident-specific catalogue and use server-provided source links. Exposure labels come from a server-side allowlist; generated explanation text remains unverified.
- Provider data handling depends on the configured provider and account plan. Configure this only after reviewing its data policy. AI requests have a bounded timeout and response size; public deployment also requires provider-appropriate cost/rate limits and abuse controls.
- AI assistance is limited to five requests per account per minute in the local single-process MVP. A 429 response includes `Retry-After`.

## Errors

Errors use one envelope: `error.code`, `error.message`, and `error.request_id`. Validation messages do not echo submitted values. Responses include the request ID in the `X-Request-ID` header when available.
