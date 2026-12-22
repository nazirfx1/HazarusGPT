<div align="center">

<a href="https://github.com/nazirfx1/Hazarus-webui">
  <img src="assets/hazarus-banner.png" alt="HazarusGPT — AI Workspace" width="100%" />
</a>

<br/>

# HAZARUSGPT

**Your AI workspace, under your control.**

Agents, knowledge bases, and automation in one self-hosted environment — with organizations, billing, and access controls built in.

[![License](https://img.shields.io/badge/license-Open_WebUI_%2B_Hazarus-dc2626)](./LICENSE)
![Version](https://img.shields.io/badge/version-v0.14.3-dc2626)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688)
![Frontend](https://img.shields.io/badge/frontend-SvelteKit-ff3e00)
![Self-hosted](https://img.shields.io/badge/self--hosted-yes-dc2626)

</div>

---

## What is HazarusGPT?

HazarusGPT is a self-hosted AI workspace built on [Open WebUI](https://github.com/open-webui/open-webui). It brings chat, agents, knowledge, and automation together in a single deployment you control — **no data leaves your infrastructure**.

Connect local models through Ollama, use OpenAI-compatible APIs for local and cloud models, or add agents through **Agent Client Protocol (ACP)**.

## Architecture

```mermaid
flowchart LR
    subgraph Clients
        U["👤 Users<br/>Web · Mobile · API"]
    end

    subgraph HazarusGPT["HazarusGPT — self-hosted"]
        FE["SvelteKit<br/>SPA + SSR"]
        BE["FastAPI<br/>REST + Socket.IO"]
        DB[("SQLite / PostgreSQL")]
        RD[("Redis<br/>(optional)")]
    end

    subgraph Intelligence
        OL["🦙 Ollama<br/>local models"]
        API["☁️ OpenAI-compatible APIs<br/>cloud & local endpoints"]
        AG["🤖 Agents<br/>ACP · MCP tools"]
    end

    subgraph Services
        SMTP["✉️ SMTP relay<br/>Resend · SES · Stalwart"]
        OAUTH["🔐 OAuth<br/>GitHub · Google"]
    end

    U --> FE --> BE
    BE --> DB
    BE --> RD
    BE --> OL & API & AG
    BE --> SMTP & OAUTH
```

## The Agent Loop

Agents in HazarusGPT aren't just prompts — they run a bounded execution loop with tools, memory, and budgets:

```
┌─────────┐   plan    ┌──────────┐   act     ┌─────────┐
│  GOAL   │ ────────► │  THINK   │ ────────► │  TOOL   │
│ prompt  │           │ (LLM)    │           │  call   │
└─────────┘           └──────────┘           └────┬────┘
     ▲                                          │
     │         ┌──────────┐   observe          │
     └─────────┤  VERIFY  │ ◄───────────────────┘
               │ result?  │
               └────┬─────┘
                    │ max_steps / max_cost reached?
                    ▼
               ┌─────────┐
               │  DONE   │ → report + artifacts
               └─────────┘
```

## Features

<table>
<tr>
<td width="50%" valign="top">

### Agents & Automation
- **Agents** — build and publish reusable AI agents with custom tools
- **Automations** — schedule recurring prompts and agent runs
- **MCP Hub** — connect Model Context Protocol servers as tools
- **Agent marketplace** — discover and install community agents

</td>
<td width="50%" valign="top">

### Collaboration
- **Teams & Channels** — organized group workspaces with mentions
- **Knowledge Bases** — RAG over your documents, synced incrementally
- **Notes & Files** — collaborative artifacts alongside chat
- **Calendar** — schedule and coordinate with your team

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Platform & Admin
- **RBAC** — granular roles: `pending` → `user` → `admin`
- **OAuth** — GitHub and Google sign-in with profile import
- **Billing & Quotas** — usage tracking, plans, and credit controls
- **Audit logs** — track sensitive actions across the workspace

</td>
<td width="50%" valign="top">

### Experience
- **ChatGPT-style auth** — two-step sign-in, password reset, email verification
- **Branded transactional email** — 8 templated emails via SMTP (Resend, SES, self-hosted…)
- **Dark mode & responsive** — polished UI on every screen size
- **Multimodal** — images, files, voice, and web search in chat

</td>
</tr>
</table>

## Request Lifecycle

How a single chat message flows through the system:

```mermaid
sequenceDiagram
    actor U as User
    participant FE as SvelteKit
    participant API as FastAPI
    participant DB as Database
    participant M as Model Provider

    U->>FE: Send message
    FE->>API: POST /api/v1/chats/:id/messages
    API->>DB: Load chat + history + files
    API->>API: AuthZ + quota + guardrails
    API->>M: Forward to Ollama / API / Agent
    M-->>API: Stream tokens
    API-->>FE: Socket.IO stream
    FE-->>U: Render response
    API->>DB: Persist message + usage
```

## Quick Start

### Docker (recommended)

```bash
git clone https://github.com/nazirfx1/Hazarus-webui.git
cd Hazarus-webui

docker build -f Dockerfile -t hazarus .

docker run -d -p 3000:8080 \
  -v hazarus-data:/app/backend/data \
  --name hazarus --restart always \
  hazarus
```

Then open [http://localhost:3000](http://localhost:3000).

> **Slim backend (API-only dev):** `Dockerfile.backend-test` builds a lightweight image without local-model dependencies — see `AGENTS.md` and `docs/DEPLOYMENT_GUIDE.md`.

### Connect Ollama (local models)

```bash
# On the Ollama host
ollama pull llama3.1

# In HazarusGPT: Admin → Settings → Connections → Ollama
# URL: http://host.docker.internal:11434  (or your LAN IP)
```

## Environment highlights

| Variable | Purpose |
|---|---|
| `WEBUI_URL` | Public URL — used in email links & OAuth callbacks |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | Transactional email (Resend, SES, Mailgun…) |
| `ENABLE_SIGNUP` | Allow public registration |
| `DEFAULT_USER_ROLE` / `ui.default_user_role` | Role for new accounts (`pending`, `user`, `admin`) |
| `ENABLE_OAUTH_PERSISTENT_CONFIG` | Manage OAuth providers from Admin → Settings |
| `WEBUI_SECRET_KEY` | **Set a strong secret in production** |

## OAuth setup

HazarusGPT supports GitHub and Google sign-in out of the box.

1. Create an OAuth app at the provider (callback: `{WEBUI_URL}/oauth/github/callback` or `/oauth/google/callback`)
2. Set credentials via env vars or **Admin → Settings → OAuth**
3. New users get the configured default role — `pending` accounts require admin approval

## Email

All transactional email is templated and branded — password reset, welcome, pending approval, account approved, password changed, new sign-in alerts, and email verification.

Point `SMTP_*` at any relay (Resend, Amazon SES, Brevo, or a self-hosted MTA like Stalwart) — no code changes needed.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | SvelteKit · Svelte · TypeScript · Tailwind · Vite |
| Backend | FastAPI · SQLAlchemy (async) · Alembic · SQLite/PostgreSQL |
| Realtime | Socket.IO · Redis (optional) |
| Auth | JWT sessions · OAuth2/OIDC · LDAP · MFA (TOTP) |
| AI | Ollama · OpenAI-compatible APIs · ACP agents · MCP tools |

## Documentation

- `docs/DEPLOYMENT_GUIDE.md` — deployment & configuration
- `AGENTS.md` — engineering standards for contributors
- Upstream docs: [docs.openwebui.com](https://docs.openwebui.com/)

## Contributing

Issues and pull requests are welcome. Please read `AGENTS.md` for the engineering workflow (skills-first development, verification requirements, and branch conventions — work happens on feature branches, never directly on `main`).

## License

HazarusGPT includes code under the **Open WebUI License**, which requires preserving the Open WebUI branding and attribution, and prior contributions under their original licenses. See [LICENSE](./LICENSE) and [LICENSE_HISTORY](./LICENSE_HISTORY) for terms and history.

HazarusGPT is built and maintained by [Softlink Solutions](https://github.com/nazirfx1).

---

<div align="center">

**HAZARUSGPT** — agents, knowledge, automation. *Your infrastructure, your models, your rules.*

<sub>Built on <a href="https://github.com/open-webui/open-webui">Open WebUI</a> · Powered by <a href="https://svelte.dev">SvelteKit</a> &amp; <a href="https://fastapi.tiangolo.com">FastAPI</a></sub>

</div>
