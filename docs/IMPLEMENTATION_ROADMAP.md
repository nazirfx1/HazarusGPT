# Hazarus AIE — Implementation Roadmap

Sequenced per directive §12, adjusted for what the audit found (see FEATURE_GAP_ANALYSIS.md). Each phase ends with a verification gate; nothing merges to `main` until Phase 8.

## Phase 0 — Audit & architectural validation ✅ (this document set)
- [x] Repository audit → `REPOSITORY_AUDIT.md`
- [x] Gap analysis → `FEATURE_GAP_ANALYSIS.md`
- [x] Licensing audit → `LICENSING_AND_DEPENDENCY_AUDIT.md`
- [x] ADRs → `ARCHITECTURAL_DECISIONS.md`
- [ ] **USER ACTION:** licensing decision (ADR-001)
- [ ] Verify `retrieval/` vector backend + `automations.py`/`agents/runner.py` capabilities (spike, feeds Phase 5/6)

## Phase 1 — Hazarus design foundation (frontend)
Build the token system + brand components *additively*; rebrand surfaces only where license permits (dev/staging ≤50 users is fine for internal testing).
- Brand tokens (`--brand-red`, obsidian/graphite scales) in `tailwind.css`
- Theme seeds: dark = obsidian/graphite, light = white/soft-white
- Logo/favicon/title behind `WEBUI_NAME`-style config seam
- Redesign auth pages, sidebar, dashboard shell
- **Gate:** `npm run check` + `npm run test:frontend` green; visual QA both themes

## Phase 2 — Core AI workspace hardening
Chat is already strong. Work = polish gaps: conversation search UX, export coverage, model comparison view, error/empty states audit. Mostly frontend + selective backend.

## Phase 3 — SaaS & multi-tenancy (largest backend phase)
- `tenants`, `tenant_memberships` models + Alembic migration
- Tenant scoping in `access_control.py`; `tenant_id` on tenant-owned resources
- Organization Hub UI on top of existing teams/groups
- **Gate:** cross-tenant isolation test suite (release-blocking per directive)

## Phase 4 — Model Hub & Agent Studio
- Model Hub: provider health/cost/usage surfacing on existing models router
- Agent Studio: product UI over `utils/agents/runner.py` — creation form, templates (10 listed), versioning, execution history, permission gates
- **Gate:** agent executes authorized task end-to-end; history recorded

## Phase 5 — Knowledge & MCP
- Verify/extend `retrieval/` (pgvector decision), doc-level authz enforcement test
- MCP Hub UI: server CRUD, tool discovery, per-tool toggles, credential vault, connection tests, audit log
- **Gate:** unauthorized tool call blocked; doc from unauthorized collection unretrievable

## Phase 6 — Automation & Marketplace
- Spike: can `automations.py` express directive workflows? If not → visual builder on top of it; Temporal only if justified (ADR-005)
- Marketplace: schema + publish/install controls, no auto-execution of third-party code

## Phase 7 — Enterprise, billing & analytics
- Subscription plans + metering on analytics pipeline
- Admin console extensions: tenant/billing/provider views
- Org analytics filters (date/org/user/provider/model)

## Phase 8 — Security, testing & production
- Tenant isolation suite, MCP security tests, agent permission tests
- OWASP/LLM threat model docs (`SECURITY_ARCHITECTURE.md`, `THREAT_MODEL.md`, `DATA_PROTECTION.md`, `INCIDENT_RESPONSE.md`)
- Docker dev/staging/prod compose split, backup/restore scripts, load test
- Full dependency license scan; docs package completion
- **Gate:** no critical security or isolation defects; reproducible deploy

## Parallel tracks
- Licensing outreach (user) — gates only final branding removal
- `docs/PROGRESS.md` updated at every milestone commit
