# Hazarus AIE — Repository Audit

**Date:** 2026-12-20
**Commit audited:** `c4ede0fbe` (branch `Dev`)
**Auditor:** Devin

## 1. Identity of the codebase

- **Base project:** Open WebUI, version **0.14.3** (`package.json`), Python package `open-webui` (`pyproject.toml`, version dynamic via `hatch_build.py`).
- **License:** `LICENSE` = **Open WebUI License** (custom, not OSI). See `LICENSING_AND_DEPENDENCY_AUDIT.md` — branding clause is a hard constraint.
- **This is NOT stock Open WebUI.** The fork already contains substantial custom extensions (~10k lines of custom routers alone) that overlap heavily with the Hazarus directive. The audit below reflects the actual tree, not upstream docs.

## 2. Stack (verified)

| Layer | Reality |
|---|---|
| Frontend | SvelteKit + Svelte + TypeScript, Vite, Tailwind CSS v4 (`@import 'tailwindcss'`), i18next. `src/routes/(app)/` is the main app shell. |
| Backend | Python, FastAPI (`backend/open_webui/main.py`), SQLAlchemy async models in `backend/open_webui/models/`, Alembic migrations in `backend/open_webui/migrations/`. |
| DB | SQLAlchemy models; default SQLite (`internal/db.py`), Postgres supported via `DATABASE_URL`. |
| Realtime | Socket.IO (`backend/open_webui/socket/`). |
| Package mgmt | npm (`package-lock.json`), Python via `uv` (`uv.lock`, `pyproject.toml`). |
| Tests | `test/` (pytest backend), Vitest frontend (`npm run test:frontend`), Playwright compose file exists. |

## 3. Directory structure (actual)

```
src/                  SvelteKit frontend
  routes/(app)/       admin, artifacts, automations, c, calendar, canvases,
                      channels, folders, home, library, notes, playground,
                      settings, tasks, teams, workspace
  lib/components/     ~30 top-level component dirs incl. custom: automations,
                      calendar, canvas, channel, comments, notes, teams,
                      workspace, artifacts, admin, auth
backend/open_webui/
  routers/            48 routers — see §4
  models/             48 model modules — see §4
  utils/              incl. agents/runner.py, machines/tunnel.py, tools.py
  retrieval/          RAG/knowledge pipeline
  storage/            provider interface (local/S3/GCS/Azure)
static/               assets, pyodide
test/                 pytest suite
docs/                 currently only SECURITY.md
docker-compose*.yaml  dev, gpu, api, data, otel, playwright variants
```

## 4. Existing capability map (what is ALREADY built)

Stock Open WebUI capabilities present: auth (JWT, OAuth, SAML, SCIM, MFA routers exist), RBAC via groups/roles, chats with streaming, folders, files, knowledge bases + RAG (`routers/knowledge.py`, `retrieval/`), model management + OpenAI/Ollama providers (`routers/models.py`, `openai.py`, `ollama.py`), tools/functions/pipelines, prompts, memories, evaluations, analytics, tasks, notifications, images/audio/video.

**Custom extensions already in this fork (verify before rebuilding anything):**

| Area | Evidence |
|---|---|
| **Teams** | `routers/teams.py`, `models/teams.py`, `src/routes/(app)/teams`, `TeamRole`, `team_permission` — org-like grouping with permissions already exists |
| **Fine-grained ACLs** | `models/access_grants.py` — `AccessGrant` table: resource_type × principal(user/group/team/anyone) × read/write. This is an ABAC foundation |
| **MCP** | `routers/mcp.py` — exposes Open WebUI tools **as** MCP servers over Streamable HTTP; `utils/tools.py` `connect_mcp_server` consumes external MCP connectors; `AddToolServerModal.svelte` |
| **Machines/edge** | `routers/machines.py` (1021 lines), `AddMachineModal.svelte`, `utils/machines/tunnel.py` — remote machines with secure tunnel |
| **Agent runtime** | `utils/agents/runner.py` (referenced by mcp.py), `routers/runtimes.py`, `AddRuntimeModal.svelte` — agent execution infra exists |
| **Automation** | `routers/automations.py` (797 lines) + `src/routes/(app)/automations` — NOT the visual workflow builder the directive wants, but a real automation engine exists |
| **Channels** | `routers/channels.py` (2442 lines) — largest custom module; chat-channel integrations |
| **Skills** | `routers/skills.py` (880 lines), `models/skills.py` — agent skill system |
| **Calendar, Notes, Canvases, Comments, Pins, Apps, Sessions, Evaluations, Tether** | All present as routers + routes + models |

## 5. Frontend theming reality (important for Phase 1)

`src/tailwind.css` defines a **token-driven theme system**: `--app-bg`/`--app-fg` seeds generate the entire `base-*` scale via `color-mix`, and `--color-base-*` fall back to `--app-base-*`. Components already use `bg-base-*`/`text-base-*` utilities almost everywhere.

**Consequence:** the Hazarus red/black/white rebrand is mostly a matter of:
1. Defining brand seed values (`--app-bg`, `--app-fg`, plus new `--brand-*` tokens for `#DC2626` red scale).
2. Replacing literal color utilities where they exist (`blue-600` checkbox accent at `tailwind.css:197-226`, `focus:ring-blue-500`, etc.).
3. Swapping logo/favicon/title strings.

This is far cheaper than a component rewrite — the directive's "preserve" principle is satisfied by extending the token system, not replacing it.

## 6. Command surface (from AGENTS.md, verified in package.json/pyproject)

- `npm run check` — svelte-check
- `npm run lint` — eslint + pylint
- `npm run test:frontend` — vitest
- `npm run build` — production (crypto:verify + pyodide:fetch first)
- Backend: pytest via `uv`/`pyproject.toml`

## 7. Gaps vs. the Hazarus directive (summary — detail in FEATURE_GAP_ANALYSIS.md)

- **No true multi-tenancy.** Teams/groups exist but there is no tenant entity, no RLS, no tenant-scoped providers/billing. This is the largest architectural gap.
- **No billing/subscriptions/marketplace.** Nothing exists.
- **No visual workflow builder** (automations engine exists; node editor does not).
- **No dedicated Agent Studio UI** (agent runtime + skills exist; no creation/versioning UI per directive spec).
- **No pgvector/RAG vector store** beyond existing `retrieval/` pipeline (verify DB backend used).
- **Branding**: still Open WebUI marks; LICENSE clause 4 restricts white-label >50 users.

## 8. Risks identified

1. **Licensing** — Open WebUI License §4 prohibits removing Open WebUI branding for >50 end users without written permission. Full rebrand is license-gated. (See licensing doc.)
2. **Fork divergence** — heavy custom code means upstream sync is already non-trivial; every new module increases it. Mitigate: keep Hazarus modules in clearly separated packages/routes.
3. **Windows dev env** — repo targets Linux/Docker; local dev on Windows may hit path/permission issues in backend tests.
4. **No `docs/` content** — all required engineering docs must be created.
