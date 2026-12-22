# Security Architecture — Hazarus AIE

## Authentication & sessions

- JWT bearer + browser cookie sessions; `WEBUI_SECRET_KEY` **required** when auth enabled (backend refuses to start without it — verified in `env.py`).
- MFA (TOTP), SAML, SCIM, OAuth all present (`routers/mfa.py`, `saml.py`, `scim.py`).
- Session binding, refresh rotation, bearer-session kill-switch via env.

## Authorization

- RBAC: `admin`, `user`, `pending` roles + per-user `permissions` workspace map.
- ABAC: `access_grant` table — resource × principal(user/group/team/anyone) × read/write.
- Teams: owner/member roles, `can_see_team`/`is_team_owner` server-side checks.
- New modules enforce ownership server-side: agents (owner or public), marketplace (publisher/admin review gate), billing (team owner or admin for org resources).

## Secrets & credentials

- `.env` git-ignored; never committed (verified — no secrets in history).
- `.gitignore` hardened: `*.pem/*.key/*.p12/*.pfx/id_rsa*` etc. blocked.
- Provider API keys stored via existing config/secrets mechanism — never in code.
- `WEBUI_SECRET_KEY`, `POSTGRES_PASSWORD` required via `${VAR:?}` in prod compose.

## AI-specific controls (status)

| Control | Status |
|---|---|
| Agent guardrails (max_steps, cost cap fields) | ✅ schema + enforced bounds (1–100 steps) |
| Tool/MCP authorization | 🟡 existing tool permission checks; per-tenant MCP creds pending |
| Agent unrestricted execution | ✅ agents produce chats; no direct shell access added |
| Marketplace third-party code | ✅ review gate (`review_status`) before installable; no auto-execution |
| Prompt-injection defense | ❌ not implemented — Phase 8 item |
| Tenant isolation | ❌ see MULTI_TENANCY.md |

## Transport & infra

- HTTPS terminated at reverse proxy (deploy behind Traefik/nginx — see DEPLOYMENT_GUIDE).
- Prod compose: Postgres/Redis not published; only app port exposed; healthchecks on.
- Rate limiting: existing middleware; per-endpoint limits pending for new routers.

## Audit

- `activity` router + events system exist; new modules should emit audit events (TODO: wire billing/marketplace/admin actions into audit log — Phase 8).
