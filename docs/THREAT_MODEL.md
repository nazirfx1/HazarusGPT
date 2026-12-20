# Threat Model — Hazarus AIE (initial)

## Assets
User data, conversations, uploaded files, provider API keys, agent definitions, billing/subscription records, marketplace listings, MCP credentials, audit logs.

## Top threats & current mitigations

| Threat | Vector | Mitigation today | Gap |
|---|---|---|---|
| Cross-user data access | API IDOR | Ownership checks in routers; access_grant | New modules must keep pattern; isolation tests pending |
| Tenant/org data leak | Shared resources | team scoping + access_grant | No tenant-wide isolation yet (MULTI_TENANCY.md) |
| Secret leakage | Repo/commits/env | .gitignore hardened, pre-push hook, env-only secrets | Rotate any historically exposed keys |
| Malicious marketplace code | Install & run | review_status gate, no auto-exec | Resource-level install cloning not built — do not bypass review |
| Agent abuse | Runaway executions/cost | max_steps bound, max_cost_micros field, execution records | Cost enforcement not yet wired to billing metering |
| MCP tool misuse | External servers | existing tool permission checks | Per-tenant creds, domain allowlists, rate limits pending |
| Prompt injection | Documents/chat | — | No dedicated defense yet; treat all retrieved content as untrusted |
| Auth attacks | Login/MFA | MFA, session binding, rate limits | Continuous monitoring pending |
| Supply chain | deps | pinned locks (package-lock, uv.lock), SBOM script | Scheduled `npm audit`/`pip-audit` in CI pending |

## Release-blocking (per directive)
- Any cross-tenant access succeeding.
- Any secret in git history/tracked files.
- Marketplace install bypassing review.
- Agent executing without recorded execution + guardrails.
