# Architectural Decisions

## ADR-001 — Licensing gate on white-label rebrand
**Status:** BLOCKED pending external licensing decision.
Open WebUI License §4 prohibits removing Open WebUI branding for deployments >50 end users/30 days without written permission. Hazarus rebrand work proceeds in two tracks:
- **Track A (unblocked):** all backend modules, tenant system, Agent Studio, MCP Hub, Knowledge, Automation, Billing — none require branding removal.
- **Track B (gated):** logo/favicon/title/attribution removal. Implement behind a single `BRAND_ASSETS` config seam so the swap is one commit once licensed.
**Consequence:** Phase 1 branding work = build the Hazarus token system + components *alongside* existing theme, not rip-and-replace.

## ADR-002 — Extend the token theme system, don't rewrite components
`src/tailwind.css` already generates the full `base-*` scale from `--app-bg`/`--app-fg` seeds. Add `--brand-*` tokens (Hazarus red scale `#DC2626`/`#991B1B`, obsidian `#09090B`, graphite `#18181B`, `#27272A`) mapped into `base-*` per theme, then sweep literal color utilities (`blue-600` checkbox, `focus:ring-blue-500`, etc.). Preserves every existing screen — satisfies "Preserve" principle.

## ADR-003 — Multi-tenancy design: `tenant` entity + membership, not RLS-first
Postgres RLS is attractive but this codebase runs SQLite by default and has 48 model modules with `user_id` scoping everywhere. Pragmatic path:
1. Add `tenants` + `tenant_memberships` tables; every tenant-owned resource gets `tenant_id` (nullable = personal scope).
2. Enforce isolation in the service/authorization layer (`utils/access_control.py` extension), which already centralizes permission checks.
3. Add RLS later only for Postgres deployments as defense-in-depth.
This avoids rewriting every query while still giving server-side enforcement. Revisit if a customer requires DB-level isolation → dedicated-schema deployment path documented in MULTI_TENANCY.md.

## ADR-004 — Reuse existing extensions; do not rebuild
Before building any directive module, check the existing implementation: teams≈orgs, AccessGrant≈ABAC, automations engine≈workflow backend, agent runner≈agent runtime, MCP client/server both exist. Hazarus work = productize + extend these, not parallel implementations. New code goes in clearly-named modules (`hazarus_*` routers/models or `open_webui/routers/hazarus/`) to keep fork-merge surface clean.

## ADR-005 — No new orchestration framework yet
Directive suggests LangGraph/Temporal. Existing agent runner + automations engine may suffice for v1; adopting Temporal adds operational weight (worker processes, DB schemas). Decision deferred to Phase 5/6 spike: evaluate `utils/agents/runner.py` and `routers/automations.py` capabilities first; adopt Temporal only if durable long-running workflows prove necessary.

## ADR-006 — Billing via provider abstraction, no real prices
Plans (Free/Pro/Business/Enterprise) as data; metering hooks into existing analytics pipeline; payment gateway behind interface (Stripe adapter stubbed). No invented pricing — per directive.

## ADR-008 — Agent Studio stays on the chat pipeline; runner.py is not the agent runtime
**Status:** DECIDED 2026-12-21.
`utils/agents/runner.py` is the *machine-agent* runtime — it executes provider CLIs (codex, claude-code, ACP agents) inside user-registered machines and requires `machine_id` + `provider`. Agent Studio agents are config-driven (instructions, model, tools, knowledge, guardrails) with no machine binding. Wiring Studio agents into runner.py would force machine provisioning per agent and conflate two product surfaces.
**Decision:** `/agents/{id}/execute` continues to drive `CHAT_COMPLETION_HANDLER` with the agent's tools bound; multi-step behavior comes from the chat tool-calling loop, bounded by `max_steps`/`max_cost_micros`. Durable/scheduled agent work belongs to the automations engine (`workflow_execution` already metered). If agents later need durable long-running or multi-agent orchestration, revisit under ADR-005 (Temporal evaluation) rather than stretching runner.py.
**Consequence:** KNOWN_ISSUES #7's "deep orchestration not wired" is a design boundary, not a defect. Agent versioning/executions UI shipped 2026-12-21.

## ADR-007 — Branch strategy
All work on `Dev` (current). `main` untouched until milestone merges. Pre-push hook already enforces Dev-only pushes.
