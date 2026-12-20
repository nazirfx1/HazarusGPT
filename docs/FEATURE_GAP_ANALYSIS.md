# Feature Gap Analysis — Directive vs. Actual Codebase

Legend: ✅ exists · 🟡 partial · ❌ missing · ⚠️ license-gated

## Module 01 — AI Workspace (chat)
| Requirement | Status | Notes |
|---|---|---|
| Streaming chat, history, folders, sharing, files, images, export, feedback | ✅ | Core Open WebUI + fork extensions |
| Model selection / comparison | ✅/🟡 | Selector exists; side-by-side compare not verified |
| Voice interaction | 🟡 | `routers/audio/` exists (STT/TTS); push-to-talk UX varies |

## Module 02 — Model Hub
| Requirement | Status | Notes |
|---|---|---|
| Provider registration, model discovery, connection test | ✅ | `routers/models.py`, `openai.py`, `ollama.py`; admin UI in `src/lib/components/admin` |
| Encrypted credentials | ✅ | Config/secrets handling exists |
| Usage/cost tracking, health monitoring, routing/fallback | 🟡 | Analytics exist; per-tenant providers ❌ |
| LiteLLM abstraction | ❌ | Not present; Open WebUI has its own pipeline |

## Module 03 — Agent Studio
| Requirement | Status | Notes |
|---|---|---|
| Agent runtime/execution | 🟡 | `utils/agents/runner.py`, `routers/runtimes.py`, machines tunnel — real but not directive-shaped |
| Creation UI, templates, versioning, testing, approvals | ❌ | No Agent Studio product surface |
| LangGraph orchestration | ❌ | Custom runner instead; evaluate before adopting |

## Module 04 — MCP Hub
| Requirement | Status | Notes |
|---|---|---|
| MCP client (connect external servers, tool discovery) | ✅/🟡 | `utils/tools.py connect_mcp_server`, `AddToolServerModal`; per-tool enable/disable partially via tool settings |
| MCP server exposure | ✅ | `routers/mcp.py` |
| OAuth, per-tenant creds, rate limits, audit, network restrictions | 🟡/❌ | Auth exists; tenant scoping & guardrails missing |
| Named integrations (WhatsApp/Telegram/GitHub…) | ❌ | Connectors must be built per-integration |

## Module 05 — Knowledge Hub
| Requirement | Status | Notes |
|---|---|---|
| Upload, collections, chunking, embeddings, RAG, citations | ✅ | `routers/knowledge.py`, `retrieval/` — mature |
| Hybrid search, versioning, re-index, doc-level authz | 🟡 | AccessGrant ACLs exist; verify retrieval-time enforcement |
| pgvector | 🟡 | Verify current vector backend; may be Chroma/sqlite-vec — audit `retrieval/` |

## Module 06 — Automation Hub
| Requirement | Status | Notes |
|---|---|---|
| Automation engine | 🟡 | `routers/automations.py` (797 LOC) — capabilities TBD, likely cron/event automations |
| Visual node editor, Temporal, templates | ❌ | Not present |

## Module 07 — Marketplace
| ❌ | Nothing exists. Build foundations only (schema, publish flow, install controls). |

## Module 08 — Organization Hub
| Requirement | Status | Notes |
|---|---|---|
| Teams/groups, invitations, roles | 🟡 | `teams.py` + `groups.py` + `AccessGrant` ABAC — strong base, not org-complete |
| Departments, shared workspaces/KBs, org policies, audit | 🟡/❌ | Partial via teams+access grants; no org entity/billing/audit console |
| Full RBAC role list (Owner/Admin/Manager/Member/Guest/Billing) | 🟡 | Roles exist; mapping to directive list needed |

## Module 09 — Developer Hub
| ❌/🟡 | API keys exist (`ENABLE_API_KEYS`); no versioned `/api/v1/*` surface, webhooks, dev portal, SDK docs. |

## Module 10 — Analytics Hub
| 🟡 | `routers/analytics.py` + `analytics_sessions` model exist; directive's per-tenant/provider/agent filtering needs extension. No fabricated stats — compliant. |

## Module 11 — Security Center
| 🟡 | MFA (`mfa.py`), sessions, SAML/SCIM, audit-ish activity router exist. Missing: security dashboard, AI-specific guardrails (prompt-injection defense, agent quotas), tenant isolation tests. |

## Module 12 — Admin Console
| 🟡 | `src/routes/(app)/admin` + admin routers exist for users/models/evaluations. Needs tenant/billing/provider consoles. |

## Cross-cutting
| Requirement | Status |
|---|---|
| Multi-tenancy + RLS + tenant-scoped everything | ❌ **largest gap** — no tenant entity |
| Billing/subscriptions/usage metering | ❌ |
| Hazarus branding | ⚠️ license-gated (§4); token system makes it cheap once cleared |
| Docker dev/prod/staging split | 🟡 compose files exist; prod-grade split needs work |
| Engineering docs | ❌ being created now |
