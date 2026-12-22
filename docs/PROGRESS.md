# Hazarus AIE — Progress Log

| Date | Milestone | Commit | Notes |
|---|---|---|---|
| 2026-12-20 | Repo hygiene: branch rename → `Dev`, pre-push hook, .gitignore hardening | `c4ede0f` | Pushes locked to Dev; secrets scan clean |
| 2026-12-20 | Phase 0 audit docs created | `92de496` | REPOSITORY_AUDIT, FEATURE_GAP_ANALYSIS, LICENSING_AND_DEPENDENCY_AUDIT, ARCHITECTURAL_DECISIONS, IMPLEMENTATION_ROADMAP |
| 2026-12-20 | Hazarus rebrand applied (≤50-user license exception confirmed) | this commit | Name→Hazarus, logo/favicon/splash/manifests replaced, brand tokens added, theme seeds → obsidian, HazarusLogo component |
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
| 2026-12-21 | ChatGPT-style auth redesign + forgot-password flow | this commit | two-step email-first sign-in/sign-up, password step with back nav, forgot/reset password screens; backend: password_reset_token table (migration c4d5e6f7a8b9), /auths/forgot-password + /auths/reset-password, SMTP env config + dev link fallback; 6 pytest pass; live-verified all flows |
| 2026-12-21 | Docs reconciled against code (phase scorecard audit) | this commit | PROGRESS/KNOWN_ISSUES/ROADMAP updated; stale items resolved; missing-features list consolidated |

## Phase scorecard (reconciled 2026-12-21)

| Phase | Status | Notes |
|---|---|---|
| 0 — Audit & docs | ✅ Complete | Licensing confirmed under ≤50-user threshold; retrieval spike resolved (`VECTOR_DB` default = pgvector in slim mode, config.py:486); automations spike resolved (automations.py + editor UI exist) |
| 1 — Design foundation | 🟡 Partial | Rebrand, brand tokens, obsidian themes, i18n sweep done. Auth page redesigned ChatGPT-style (two-step email-first, forgot/reset password). Sidebar/dashboard redesign items not evidenced — inherited upstream UI largely unchanged |
| 2 — Workspace hardening | 🟡 Audited 2026-12-21 | Search ✅ (`/chats/search` + snippet UI), export ✅ (chat JSON export, archived/folder export, share), error/empty states inherited upstream. **Missing: model comparison view** |
| 3 — SaaS & multi-tenancy | 🟢 ~80% | `tenant`/`tenant_member` tables + migration, tenants router, Org Hub UI (`/workspace/tenants`), tenant subscriptions in billing resolution, `agent.tenant_id` + 'tenant' visibility (reference resource scoping), cross-tenant isolation tests (10 pass). Remaining: `tenant_id` on chat/file/knowledge/note/folder/workflow/marketplace_install (opt-in per ADR-003) |
| 4 — Model Hub & Agent Studio | 🟢 ~90% | Agent Studio CRUD, 10 templates, version snapshots + history/restore UI, executions history UI, task execution, per-model usage on Model Hub + admin analytics. Orchestration decision recorded (ADR-008: stays on chat pipeline). Remaining: provider health view |
| 5 — Knowledge & MCP | 🟢 ~90% | MCP Hub complete (vault, audit, toggles, tests). pgvector default; doc-authz gate verified via test_retrieval_access.py (10 pass) |
| 6 — Automation & Marketplace | 🟢 ~85% | Automation editor/triggers/schedules (upstream), marketplace publish/review/install + resource cloning, workflow_execution metering |
| 7 — Billing & analytics | 🟢 ~90% | Plans, quotas (chat/agent_execution/api_call/mcp_call/workflow_execution/storage_mb), team subs, admin analytics. Payment gateway deferred by design (ADR-006) |
| 8 — Security, testing & production | 🟡 ~60% | Threat model, tenancy, deployment docs, prod compose, Dockerfile.prebuilt, backup/restore scripts, MCP/agent security tests, retrieval authz tests, agent tenant-isolation tests done. Missing: load test, tenant scoping on remaining resources, svelte-check baseline cleanup |

## Next
- Phase 3 remainder — `tenant_id` scoping on remaining resources (chat, file, knowledge, note, folder, workflow, marketplace_install) per ADR-003 opt-in pattern established on `agent`.
- Phase 8 remainder — load test, svelte-check baseline cleanup (~5,565 errors), backup/restore live drill.
- Phase 1 remainder — auth/sidebar/dashboard redesign (only rebrand/tokens shipped).
