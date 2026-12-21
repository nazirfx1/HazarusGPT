<div align="center">

<a href="https://github.com/nazirfx1/Hazarus-webui">
  <img src="assets/hazarus-banner.png" alt="Hazarus — AI Workspace" width="100%" />
</a>

<br/>

**Your AI workspace, under your control.**

Agents, knowledge bases, and automation in one self-hosted environment — with organizations, billing, and access controls built in.

[![License](https://img.shields.io/badge/license-Open_WebUI_+_Hazarus-blue)](./LICENSE)
![Version](https://img.shields.io/badge/version-v0.14.3-red)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688)
![Frontend](https://img.shields.io/badge/frontend-SvelteKit-ff3e00)

</div>

---

## What is Hazarus?

Hazarus is a self-hosted AI workspace built on [Open WebUI](https://github.com/open-webui/open-webui). It brings chat, agents, knowledge, and automation together in a single deployment you control — no data leaves your infrastructure.

Connect local models through Ollama, use OpenAI-compatible APIs for local and cloud models, or add agents through **Agent Client Protocol (ACP)**.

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

### Environment highlights

| Variable | Purpose |
|---|---|
| `WEBUI_URL` | Public URL — used in email links & OAuth callbacks |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | Transactional email (Resend, SES, Mailgun…) |
| `ENABLE_SIGNUP` | Allow public registration |
| `DEFAULT_USER_ROLE` / `ui.default_user_role` | Role for new accounts (`pending`, `user`, `admin`) |
| `ENABLE_OAUTH_PERSISTENT_CONFIG` | Manage OAuth providers from Admin → Settings |
| `WEBUI_SECRET_KEY` | **Set a strong secret in production** |

## OAuth setup

Hazarus supports GitHub and Google sign-in out of the box.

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

## Documentation

- `docs/DEPLOYMENT_GUIDE.md` — deployment & configuration
- `AGENTS.md` — engineering standards for contributors
- Upstream docs: [docs.openwebui.com](https://docs.openwebui.com/)

## Contributing

Issues and pull requests are welcome. Please read `AGENTS.md` for the engineering workflow (skills-first development, verification requirements, and branch conventions — work happens on feature branches, never directly on `main`).

## License

Hazarus includes code under the **Open WebUI License**, which requires preserving the Open WebUI branding and attribution, and prior contributions under their original licenses. See [LICENSE](./LICENSE) and [LICENSE_HISTORY](./LICENSE_HISTORY) for terms and history.

Hazarus is built and maintained by [Softlink Solutions](https://github.com/nazirfx1).

---

<div align="center">
  <sub>Built on <a href="https://github.com/open-webui/open-webui">Open WebUI</a> · Powered by <a href="https://svelte.dev">SvelteKit</a> &amp; <a href="https://fastapi.tiangolo.com">FastAPI</a></sub>
</div>
