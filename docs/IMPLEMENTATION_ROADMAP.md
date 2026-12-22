# Hazarus AIE — Implementation Roadmap

Sequenced per directive §12, adjusted for what the audit found (see FEATURE_GAP_ANALYSIS.md). Each phase ends with a verification gate; nothing merges to `main` until Phase 8.

## Phase 0 — Audit & architectural validation ✅ (this document set)
**Status: Complete** — licensing confirmed under ≤50-user threshold; spikes resolved (VECTOR_DB default = pgvector in slim mode; automations.py + editor UI exist upstream).
- [x] Repository audit → `REPOSITORY_AUDIT.md`
- [x] Gap analysis → `FEATURE_GAP_ANALYSIS.md`
- [x] Licensing audit → `LICENSING_AND_DEPENDENCY_AUDIT.md`
- [x] ADRs → `ARCHITECTURAL_DECISIONS.md`
- [x] **USER ACTION:** licensing decision (ADR-001) — confirmed under ≤50-user threshold (KNOWN_ISSUES #1)
- [x] Verify `retrieval/` vector backend + `automations.py`/`agents/runner.py` capabilities (spike, feeds Phase 5/6) — resolved: VECTOR_DB defaults to pgvector (slim); automations.py + editor UI exist; runner.py is the machine-agent runtime, not Agent Studio orchestration

## Phase 1 — Hazarus design foundation (frontend)
**Status: Partial** — rebrand, brand tokens, obsidian themes, i18n sweep done (≤50-user license exception). Auth/sidebar/dashboard redesign items not yet evidenced; inherited upstream UI unchanged.
Build the token system + brand components *additively*; rebrand surfaces only where license permits (dev/staging ≤50 users is fine for internal testing).
- Brand tokens (`--brand-red`, obsidian/graphite scales) in `tailwind.css`
- Theme seeds: dark = obsidian/graphite, light = white/soft-white
- Logo/favicon/title behind `WEBUI_NAME`-style config seam
- Redesign auth pages, sidebar, dashboard shell
- **Gate:** `npm run check` + `npm run test:frontend` green; visual QA both themes

## Phase 2 — Core AI workspace hardening
**Status: Audited 2026-12-21** — search and export verified present (upstream). Remaining deliverable: model comparison view — not yet built.
Chat is already strong. Work = polish gaps: conversation search UX, export coverage, model comparison view, error/empty states audit. Mostly frontend + selective backend.

## Phase 3 — SaaS & multi-tenancy (largest backend phase)
**Status: ~80%** — `tenant`/`tenant_member` models + Alembic migrations (`f6a7b8c9d0e1`, `c3d4e5f6a7b8`), tenants router, Org Hub UI (`/workspace/tenants`), tenant subscriptions via `Billing.resolve_owner`, `agent.tenant_id` + `tenant` visibility as reference resource scoping, isolation tests in `test_tenants.py` (10 pass). Remaining: `tenant_id` on chat/file/knowledge/note/folder/workflow/marketplace_install.
- ~~`tenants`, `tenant_memberships` models + Alembic migration~~ ✅ (`tenant`, `tenant_member`)
- ~~Tenant scoping in authorization layer; `tenant_id` on tenant-owned resources~~ 🟡 service-layer enforcement live for agents; remaining resources opt-in
- ~~Organization Hub UI~~ ✅ `/workspace/tenants`
- **Gate:** cross-tenant isolation test suite — 🟡 agent-scope tests pass; extend as resources gain `tenant_id`

## Phase 4 — Model Hub & Agent Studio
**Status: ~90%** — Agent Studio CRUD, 10 templates, version snapshots + history/restore UI, executions history UI, guardrails, task execution, per-model usage on Model Hub + admin analytics done. Orchestration decision recorded (ADR-008: Agent Studio stays on chat pipeline; `utils/agents/runner.py` is the machine-agent runtime). Remaining: provider health view.
- Model Hub: provider health/cost/usage surfacing on existing models router
- Agent Studio: product UI over `utils/agents/runner.py` — creation form, templates (10 listed), versioning, execution history, permission gates
- **Gate:** agent executes authorized task end-to-end; history recorded

## Phase 5 — Knowledge & MCP
**Status: ~90%** — MCP Hub complete: server CRUD, tool discovery, credential vault (Fernet), per-tool toggles, connection tests, audit log, mcp_call metering/quota. pgvector is configured default. Phase gate verified 2026-12-21: `test_retrieval_access.py` proves docs from unauthorized collections are unretrievable (10 cases pass); MCP tool-call blocking covered by `test_mcp_hub.py`.
- Verify/extend `retrieval/` (pgvector decision), doc-level authz enforcement test
- MCP Hub UI: server CRUD, tool discovery, per-tool toggles, credential vault, connection tests, audit log
- **Gate:** unauthorized tool call blocked; doc from unauthorized collection unretrievable

## Phase 6 — Automation & Marketplace
**Status: ~85%** — automation editor/triggers/schedules exist (upstream); marketplace publish/review-queue/install with resource cloning done; workflow_execution metered. No Temporal justified — ADR-005 stands.
- Spike: can `automations.py` express directive workflows? If not → visual builder on top of it; Temporal only if justified (ADR-005)
- Marketplace: schema + publish/install controls, no auto-execution of third-party code

## Phase 7 — Enterprise, billing & analytics
**Status: ~90%** — plans, quota enforcement across 6 resource types, team-scoped subscriptions, admin usage analytics done. Payment gateway deferred by design (ADR-006).
- Subscription plans + metering on analytics pipeline
- Admin console extensions: tenant/billing/provider views
- Org analytics filters (date/org/user/provider/model)

## Phase 8 — Security, testing & production
**Status: ~60%** — threat model/tenancy/deployment docs, prod compose, Dockerfile.prebuilt, backup/restore scripts (`scripts/backup.sh`, `scripts/restore.sh`), MCP/agent security tests, retrieval doc-authz tests, agent tenant-isolation tests done. Missing: load test, tenant scoping on remaining resources, svelte-check baseline cleanup (~5,565 errors).
- Tenant isolation suite, MCP security tests, agent permission tests
- OWASP/LLM threat model docs (`SECURITY_ARCHITECTURE.md`, `THREAT_MODEL.md`, `DATA_PROTECTION.md`, `INCIDENT_RESPONSE.md`)
- Docker dev/staging/prod compose split, backup/restore scripts, load test
- Full dependency license scan; docs package completion
- **Gate:** no critical security or isolation defects; reproducible deploy

## Parallel tracks
- Licensing outreach (user) — gates only final branding removal
- `docs/PROGRESS.md` updated at every milestone commit
