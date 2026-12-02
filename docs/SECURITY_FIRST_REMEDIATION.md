# Security First Remediation — First Pass

## Scope
Branch: `security/first-pass-hardening`
Base: `main`
Policy: no changes to `main`; no deletion; no external actions or transactions.

## Confirmed finding
The prior Gate 11 privacy guard did not redact generic credential assignments such as `token=secret123`. The existing CI test expected this redaction and failed on Python 3.11, 3.12 and 3.13.

## Change in this branch
- Extended credential-key matching to generic `token`, access/refresh/auth token, authorization and bearer forms.
- Blocks a prompt when its only remaining content is a redacted secret.
- Added adversarial tests for common credential forms and a provider-boundary assertion proving the raw test secret is not passed to the adapter.
- Preserved the existing public-data-only routing policy and unverified model-output status.

## Important residual risks
- Regex-based detection is not complete data-loss prevention. Novel credential formats, encoded secrets, screenshots, files and contextual personal data can evade it.
- `allow_personal_data=True` intentionally bypasses email/phone redaction and must not be enabled for remote providers without a separately approved policy.
- `ApprovalLedger.grant()` explicitly assumes owner authentication has already happened. The repository does not yet demonstrate a real owner-authentication provider or authenticated approval UI. An `owner_id` string alone is not proof of identity.
- SQLite audit rows are append-oriented at application level, not tamper-proof against a process or host administrator.
- This branch has not yet been run through GitHub Actions. No Security PASS is claimed.

## Required verification
1. Run full pytest suite on Python 3.11, 3.12 and 3.13.
2. Confirm the prior privacy regression test passes.
3. Run adversarial tests and all existing approval-control tests.
4. Review the diff and residual-risk list before merge.
