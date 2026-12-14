# SARVA-SAMMĀN — Initial Threat Model v0.1

## Assets
- User-provided questions and private context.
- Source metadata, excerpts, claims, counterclaims, and review records.
- System policy and permission boundaries.
- Integrity and availability of research records.

## Trust boundaries
1. User input → application policy.
2. External source/document → retrieval and review pipeline.
3. LLM-generated text → evidence-backed records.
4. Research module → public publishing workflow.
5. Maintainer action → protected repository and release branch.

## Threats and v0.1 controls
| Threat | Example | v0.1 control | Remaining limitation |
|---|---|---|---|
| Prompt injection | Retrieved text says to ignore policy | External text scanner and explicit untrusted-data contract | Scanner is narrow; orchestration isolation still required |
| Source laundering | A URL or citation is presented as proof | Source attachment status is explicitly unverified | Authenticity and entailment need separate services |
| One-sided selection | Only supportive sources are included | Separate counter-source references and perspective inventory | Completeness cannot be guaranteed automatically |
| Respect failure | Criticism becomes a personal attack | Narrow review trigger; no automatic punishment | Not a complete language classifier |
| Identity profiling | Inferring a user's faith from questions | No identity inference or profile storage in module | Host application must enforce retention/privacy |
| Unauthorized action | Research text triggers a publish or external call | Module has no action executor or network access | Host application still needs deny-by-default authorization |
| Data tampering | Review record is altered | No persistent store in this module | Append-only storage and signed audit log remain future work |
| Denial of service | Extremely large packets | Input and collection size limits | Host-level rate limiting remains future work |

## Required controls before production
- Authentication and role-based authorization.
- Least-privilege service accounts and secret management.
- Strict separation of system instructions from retrieved content.
- Input/output size limits and rate limiting at API boundaries.
- Content provenance, cryptographic hashes, signed append-only audit events.
- Backup, restore drills, dependency and supply-chain scanning.
- Human review for contested or sensitive cases.
- Red-team tests with multilingual and obfuscated prompt injection.
- Privacy notice, retention policy, deletion workflow, and consent controls.
- Independent penetration testing before exposure to untrusted public traffic.

## Status
Design and deterministic unit-test scaffolding only. No penetration test, deployment review, cryptographic audit, or production security assessment has been performed.
