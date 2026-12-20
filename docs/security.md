# Security notes

This document records implemented local MVP safeguards and remaining security requirements; it is not a production security certification.

- Collect only incident information needed to make recommendations. Never request account passwords, one-time codes, or full payment card credentials.
- Account identifiers, copied security alerts, sending/receiving bank names, caller/sender identifiers, and reported message text are sensitive data stored with the incident. The local MVP does not encrypt incident fields at the application layer; protect the database and host, and do not use real sensitive data in demos.
- Keep secrets in local ignored environment files or a managed secret store. Commit placeholders only.
- Enforce user ownership checks in backend operations for incidents, actions, and evidence. Incident list, read, and update operations must scope every query to the authenticated account.
- Store only password hashes and digests of high-entropy session/CSRF tokens. Set session cookies `HttpOnly`, `SameSite=Lax`, and `Secure` outside local development. Protect cookie-authenticated write operations with CSRF validation and a configured origin allowlist.
- Keep account self-registration disabled outside local development. Login attempts are limited to 10 per normalized email/client-address pair and 40 per client address in a rolling five-minute window. AI assistance is limited to five requests per account per minute. These limits are bounded, in-memory controls for one local application process; they reset on restart and are not shared across workers. A public or multi-worker deployment needs shared rate limiting, trusted proxy configuration, and additional abuse monitoring.
- Treat evidence uploads as untrusted: enforce a size cap, strict type allowlist and signature checks, generate storage names, restrict access to the owning account, and serve downloads as attachments with `nosniff` rather than inline from the application origin.
- The local evidence adapter does not encrypt files at the application layer. Keep its directory private and host volume protected; production evidence storage needs encryption, retention/deletion controls, malware handling, and a tested backup/recovery policy.
- External AI processing requires per-request user consent. Send only allowlisted structured intake signals and recovery statuses; exclude account identifiers, copied alert/call/message text, bank names, sender IDs, incident titles, notes, app names, evidence metadata, and file contents. Never log provider credentials, prompts, or provider response bodies. Review the provider's data policy before configuring credentials.
- Redact personal details, tokens, credentials, and evidence contents from logs.
- Minimize information sent to AI providers. Validate model output and label generated content; do not treat model text as verified fact or official guidance.
- Keep official guidance sources visible and record when each source was last reviewed.
- Use least-privilege database credentials, parameterized queries, and reviewed schema migrations.
- Configure restrictive CORS, shared rate limits, secure authentication, and CSRF protections before public deployment. Do not trust forwarded client-address headers unless requests pass through a specifically configured trusted proxy.
- The application must not claim it has scanned a device, contacted an institution, reversed a transaction, restored an account, or filed a complaint unless such an operation is actually implemented and verified. Those operations are outside the current product scope.
