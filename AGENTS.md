# AGENTS.md — Hazarus WebUI Engineering Standard

This file is the permanent instruction file for this repository. Read it before starting every development task.

## 1. Mandatory Primary Skills

Four skills are the permanent primary engineering standards for ALL development tasks. Invoke them before any response or action (see `.agents/skills/using-superpowers/SKILL.md`).

| Priority | Skill | Source | Responsibility |
|---|---|---|---|
| 1 | Superpowers (`using-superpowers`, `brainstorming`, `systematic-debugging`, `test-driven-development`, `writing-plans`, `executing-plans`, `verification-before-completion`, etc.) | `obra/superpowers` | Engineering workflow, planning, TDD, debugging, verification |
| 2 | `frontend-design` | `anthropics/skills` | UI/UX, visual design, typography, spacing, interactions |
| 3 | `vercel-react-best-practices` | `vercel-labs/agent-skills` | React/Next.js architecture and performance (applies only where React/JSX exists — this project is primarily SvelteKit; apply transferable principles) |
| 4 | `web-design-guidelines` | `vercel-labs/agent-skills` | Accessibility, WCAG, responsive design, semantic HTML, UX quality |

### Reinstallation

```bash
npx skills add obra/superpowers
npx skills add anthropics/skills --skill frontend-design
npx skills add vercel-labs/agent-skills --skill vercel-react-best-practices
npx skills add vercel-labs/agent-skills --skill web-design-guidelines
```

### Skill invocation rules

- Invoke relevant skills BEFORE any response, exploration, or code change — including clarifying questions.
- Process skills first (brainstorming/systematic-debugging), then implementation skills.
- If a skill is unavailable, report it and do not silently claim it was applied.
- User instructions in this file take precedence over skills.

## 2. Engineering Workflow

For every task: **READ SKILLS → INSPECT PROJECT → PLAN → IMPLEMENT → TEST → VERIFY → REPORT**

1. **Inspection** — repo structure, tech stack, docs, related components/services/APIs, dependencies, regression risks.
2. **Planning** — define outcome, identify frontend/backend/DB changes, security and performance implications, structured plan, test cases before implementation.
3. **Implementation** — clean modular reusable code, follow conventions, validate inputs, server-side authorization, no unnecessary dependencies.
4. **Testing** — TDD where applicable; test new functionality, affected existing functionality, auth, APIs, migrations, responsive layouts, accessibility.
5. **Verification** — run project checks and confirm output before claiming success. Do not report a test as passed unless it was actually executed.
6. **Completion report** — what was implemented, files modified, DB changes, security improvements, tests performed, build results, unresolved issues.

## 3. Project Preservation Rules

- Preserve existing architecture unless a change is justified.
- Preserve fonts, typography, color system, branding, components, functionality, and business logic.
- Do not remove features or replace working implementations without explicit authorization.
- No breaking changes; maintain compatibility with existing DB schemas and APIs.
- Maintain existing authentication and authorization rules.
- New features must integrate naturally into the existing app — do not redesign the whole app for a small change.

## 4. Tech Stack & Commands

- **Frontend**: SvelteKit + Svelte + TypeScript (`src/`), Vite, Tailwind, i18next.
- **Backend**: Python (`backend/`), managed via `pyproject.toml`/`uv`.
- **Package manager**: npm (`package-lock.json`); Python via `uv` (`uv.lock`).

```bash
npm run check          # svelte-check typecheck (also: lint:types)
npm run lint           # eslint --fix + check + pylint backend
npm run test:frontend  # vitest
npm run build          # production build (runs crypto:verify + pyodide:fetch first)
npm run format         # prettier
npm run format:backend # ruff format
```

Backend tests use pytest (see `pyproject.toml`, `test/`).

## 5. Security Requirements

- Secure auth/session handling; server-side authorization; RBAC where applicable.
- Input validation/sanitization; parameterized queries; safe transactions.
- Tenant/user isolation where applicable; audit logging for sensitive operations.
- OWASP awareness (XSS, injection, CSRF); error handling without leaking sensitive info.
- No hardcoded credentials, API keys, or secrets. Use `.env` / environment variables.

## 6. Standing Execution Rules

- **Repository**: Work on the complete Open WebUI Git repository in this workspace.
- **Branch**: All feature work happens on `feature/hazarus-aie-transformation` (create it if missing; never commit directly to `main`/`master`).
- **Environment**: Development/staging only — never production.
- **Database**: Use a separate development database; never touch production data.
- **Secrets**: API keys and credentials via environment variables / development secrets only — never hardcode or commit them.
- **Git**: Commit after each major milestone with a clear message.
- **Verification**: Run tests AND visually inspect every major page affected by a change before reporting completion.

## 7. Local Development

- Docker-based dev is supported (`docker-compose*.yaml`, `Dockerfile`).
- Do not silently replace the existing database/backend architecture.
- Ensure the app runs locally without undocumented external services.

## 7. Definition of Done

Work is complete only when: implementation matches the plan, tests were written/run and pass, `npm run check`/`lint`/`build` (as applicable) succeed, visual/responsive QA done for UI changes, and a completion report is provided.
