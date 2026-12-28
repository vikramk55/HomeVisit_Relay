# Security and deployment boundaries

## Data and operational scope

Synthetic single-organization operational demonstration only. Do not ingest real patient records, clinical information, prescriptions, clinical advice, medication temperature thresholds, or actual credentials. The roster/cases are fictional. Quality release and temperature signals are discrete simulated upstream inputs. No medication decision or outbound communication is automated.

## Trust boundaries

- Local mode: the operator chooses a fictional persona. The backend issues a 256-bit opaque token, persists only its digest, expires it after one hour and revokes it on logout. Local sign-in is intentionally open on the loopback demo; never expose it publicly.
- Protected profile: exact HTTPS origin, external OIDC authority/audience/client/access scope, operator-managed JWKS/subject assignments, PostgreSQL TLS verification. Demo login/reset are disabled. Tokens require RS256, known key ID, signature, issuer, audience, expiry, issued-at, subject, permitted client and scope. Only provisioned immutable subject assignments grant roles; patient/nurse require exact scope. JWKS and assignments are read each request; protect files and rotate keys with the IdP.
- No UI role header grants access. Case commands check server-side role and object scope. Patient/nurse projections omit staff evidence. Pydantic validates schema and inputs; React renders text and SQL uses bound parameters. Cross-case reservations and revisions execute atomically; replay does not duplicate audit events.
- Model context contains only closed blocker/action codes; no identities, free text, shipment metadata, patient data or credentials. Ollama endpoint fixed to loopback, redirects/proxies disabled, model allowlist, exact output action validation. No tools or autonomous approvals. Inference outside transaction; late response rejected on revision mismatch; no raw model text displayed. Two process-local slots, persistent daily per-principal reservations, bounded response/output tokens. HTTP timeout is not a hard wall-clock guarantee. Invalid/unavailable model gives explicit fallback, no automatic retry.
- API errors are safe; logs contain generated request ID, status, latency and provider/fallback labels. Audit contains fictional operational evidence, not credentials. Production monitoring and tamper-evident retention are not provisioned.
- No production secrets in code. Inject database DSN using a restricted secret file, TLS verify-full and trusted CA. JWKS public keys only; assignments restricted config. No model API key.
- Same-origin frontend, CSP on Nginx, no-store API responses, tab-scoped token storage. Configure exact callbacks/redirects. Session storage is not protection against arbitrary script execution. IdP owns password/MFA/login policy.

## OWASP-aligned review

| Risk | Defense | Remaining verification |
|---|---|---|
| A01 access control | Signed token or local opaque session; fixed scope and role | Actual IdP and independent threat review; multi-tenancy not implemented |
| A02 crypto | RS256, secret injection, TLS-verified production DB, encrypted RDS template | Confirm deployed TLS/storage/KMS, restore |
| A03 injection | Bound SQL, typed input, React text rendering | Independent penetration test |
| A04 design | Readiness gates, HITL, no clinical/model execution authority | Real source contracts and domain review |
| A05 config | Fail-closed protected settings, no debug docs, private DB | Rendered config and network review |
| A06 dependencies | Pinned locks, SCA CI | Image scans and ongoing patching |
| A07 auth | OIDC, expiring/revocable demo sessions | Actual tenant integration, token lifecycle and MFA |
| A08 integrity | npm integrity lock, pinned CI actions | Signed releases, branch protection, SBOM |
| A09 monitoring | Status/latency/failure logging and audit | Centralized alerting, drills, tamper-evident retention |
| A10 SSRF | Fixed loopback model target, no user URLs or server-side discovery | Network segregation |

No blanket claim of OWASP compliance, healthcare regulatory compliance or production certification. Use only synthetic data.
