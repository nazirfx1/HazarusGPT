# Hazarus AIE — Progress Log

| Date | Milestone | Commit | Notes |
|---|---|---|---|
| 2026-12-20 | Repo hygiene: branch rename → `Dev`, pre-push hook, .gitignore hardening | `c4ede0f` | Pushes locked to Dev; secrets scan clean |
| 2026-12-20 | Phase 0 audit docs created | `92de496` | REPOSITORY_AUDIT, FEATURE_GAP_ANALYSIS, LICENSING_AND_DEPENDENCY_AUDIT, ARCHITECTURAL_DECISIONS, IMPLEMENTATION_ROADMAP |
| 2026-12-20 | Hazarus rebrand applied (≤50-user license exception confirmed) | this commit | Name→Hazarus, logo/favicon/splash/manifests replaced, brand tokens added, theme seeds → obsidian, HazarusLogo component |

## Current phase
Phase 0 complete pending: (a) user licensing decision, (b) two capability spikes (`retrieval/` vector backend; `automations.py` + `utils/agents/runner.py` scope).

## Next
Phase 1 — Hazarus design tokens + branding foundation (plan: `docs/superpowers/plans/2026-12-20-hazarus-aie-phase1.md`).
| 2026-12-20 | i18n rebrand sweep (213 files, all locales + backend) | `0439f19` | All user-facing "Open WebUI" strings → "Hazarus" |
| 2026-12-20 | Agent Studio + Marketplace + Billing: backend modules, migration, frontend pages | `5e3b2d0`, `5152d68` | /api/v1/agents, /marketplace, /billing; /workspace/agents, /marketplace, /billing routes |
| 2026-12-20 | Prod compose + security/tenancy/deployment docs | this commit | docker-compose.prod.yaml, SECURITY_ARCHITECTURE, THREAT_MODEL, MULTI_TENANCY, DEPLOYMENT_GUIDE |
| 2026-12-20 | Backend runtime verification + fixes | this commit | hazarus-backend-test slim image: app boots, migration b7e4a9c2f1d8 OK, agents/billing/marketplace smoke-tested; fixed metadata reserved name, list-shadowing annotation bug, admin-check, install idempotency |
| 2026-12-20 | Usage metering wired (chat + agent_execution) | `335d56d` | log_model_usage choke point; verified agent_execution:1 in usage summary |
| 2026-12-20 | Plan quota enforcement (chat + agent_execution) | `4a96fa1` | Billing.check_quota, 429s, 6 pytest cases; plans seeded at startup; live-verified 429 |
| 2026-12-20 | Marketplace admin review queue | `91b3393` | GET /admin/review-queue + Review queue UI; verified pending→approve→install |
| 2026-12-20 | MCP Hub page /workspace/mcp | `97bc57e` | Server list, tool discovery, admin connection test via /configs/connectors/verify |
| 2026-12-20 | Nav/route fixes: marketplace+billing → /workspace/*, permission gate fix | `8cd45ce` | Pages reachable in sidebar; non-admin permission bug fixed |
| 2026-12-20 | Agent execution lifecycle + max_steps guardrail | `50d60bb` | Executions finalize on chat completion/failure; 429 at step cap; live-verified |
| 2026-12-20 | Quota coverage: api_call metering + storage_mb enforcement | `3f92096` | API-key auth metering; storage cap at upload; 7 pytest cases pass |
| 2026-12-21 | Agent task execution + per-model usage surfacing | `fa266a6` | /execute accepts task → server-side pipeline run; usage_by_model endpoint + Billing table; eslint clean; live-verified task_queued→failed lifecycle |
| 2026-12-21 | MCP Hub depth + marketplace cloning + team billing + org analytics | `10595f4` | credential vault (Fernet), MCP audit log, per-tool toggles, install resource cloning, team-scoped subscriptions, mcp_call/workflow_execution metering, admin usage analytics; migration d1e2f3a4b5c6; 14 pytest pass; live-verified |
