# Gate 7 — Public Source Acquisition & Safe Research Connector

## Purpose
Add a real HTTP(S) acquisition layer that fetches bounded public text pages, records provenance and content hashes, and can hand fetched text to Gate 6 as an unapproved ingestion record.

## Added files
- `src/ishan_mehra/public_source_acquirer.py`
- `tests/test_public_source_acquirer.py`
- `docs/GATE_7_PUBLIC_SOURCE_ACQUISITION.md`

## Operation
1. Caller supplies an HTTPS URL.
2. The hostname must be explicitly present in `allowed_hosts`.
3. DNS is resolved and every returned address must be globally routable.
4. Only standard HTTPS port 443 is accepted by default. HTTP requires an explicit opt-in.
5. Redirects are manual, bounded, and revalidated against the same host allowlist and public-address check.
6. Only HTML, plain text, JSON, and XML media types are accepted. PDF, images, archives and binary formats are rejected.
7. The response size is bounded (default 1 MB; maximum configurable 5 MB), with timeout and redirect limits.
8. HTML extraction omits script/style/noscript/SVG text. A SHA-256 digest, requested/final URL, host, content type, HTTP status, fetch timestamp, and extracted text are returned.
9. `fetch_into_gate6` sends the content to Gate 6 with URL/hash/timestamp provenance. The resulting document remains `INGESTED`; no claim is created or approved.

## Security controls
- HTTPS-only by default; no embedded credentials; standard ports only.
- Explicit hostname allowlist; no wildcard matching.
- Rejects DNS results that are not globally routable (loopback, private, link-local, multicast, reserved).
- Redirect targets are revalidated; redirect count is bounded.
- No cookies, authentication headers, browser JavaScript, downloads, form submissions, POST, or arbitrary request methods.
- Response size and request timeout are bounded.
- Fetched text is untrusted data. It must not be executed or treated as system instructions.
- The fetcher is not a browser sandbox. For production, enforce outbound network policy at the OS/container layer too.

## Important limitations and residual risks
- DNS is checked before the HTTP client connects; a DNS rebinding/time-of-check-to-time-of-use race remains possible with the standard-library transport. Use an egress proxy/firewall or a future IP-pinned transport before exposing this service to untrusted users.
- A successful HTTPS connection only protects transport to the hostname; it does not establish publisher identity or factual accuracy.
- Host allowlist entries are configuration, not proof that a site is reputable.
- No PDF parser/OCR, JavaScript-rendered content, paywall handling, semantic search, automatic claim extraction, fact-checking, or publisher reputation database is included.
- HTML text extraction is intentionally basic.
- No automatic Gate 5 source-quality score is assigned; those ratings and independence groups remain a human research judgment.
- No automatic PersistentMemory promotion.
- The feature has not been deployed as a hosted service or tested on Android networking; GitHub CI validates code behavior, not access from a user's phone.

## Zero-budget use
Python standard library only. No paid API, API key, new dependency, or subscription.

## Acceptance criteria
- HTTPS host allowlist and public DNS checks are enforced.
- Nonstandard ports, embedded credentials, private/non-public DNS targets, unsupported content types and oversized responses are rejected.
- Redirects are bounded and each destination is revalidated.
- HTML scripts/styles are not included in extracted text.
- Provenance and SHA-256 are returned.
- Gate 6 handoff stores the fetched document as INGESTED only.
- Tests pass on Python 3.11, 3.12 and 3.13.
