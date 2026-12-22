# Licensing & Dependency Audit

## 1. Primary license — Open WebUI License (custom, non-OSI)

`LICENSE` in repo root. Key clauses (verbatim summary):

- **§1–2:** Source/binary redistribution permitted with copyright + conditions retained.
- **§3:** No use of "Open WebUI" name/logo to endorse derived products without written permission.
- **§4 (critical):** Licensees are **prohibited from altering, removing, obscuring, or replacing any "Open WebUI" branding** (name, logo, visual/textual/symbolic identifiers) in any deployment or distribution, **except**:
  1. Deployments with **≤ 50 end users** (individual natural persons with direct access) in any rolling 30-day period;
  2. Written permission from the copyright holder; or
  3. *(third exception truncated in LICENSE — read full file before relying on it)*

### Consequence for Hazarus AIE

The directive requires "complete Hazarus visual identity — never leave accidental Open WebUI branding in a legally approved white-label deployment" and targets commercial SaaS markets. **A branded commercial deployment beyond 50 users requires either:**

- **(a)** An Open WebUI enterprise/commercial license or written permission — **BLOCKED on external action (user must obtain).**
- **(b)** Staying under the 50-user threshold — incompatible with the SaaS directive.
- **(c)** Architecting so Hazarus-owned modules are independent of Open WebUI frontend/backend, effectively reducing Open WebUI to an internal engine — legally gray; the license still covers the combined work. **Not recommended without counsel.**

**Decision recorded in `ARCHITECTURAL_DECISIONS.md` (ADR-001):** proceed with Hazarus module development on branch `Dev` in the dev environment, keep Open WebUI attribution intact until licensing is resolved, and gate all user-facing rebrand removal behind a documented license decision. Internal development and ≤50-user staging deployments are unaffected.

**UPDATE 2026-12-20:** User confirmed deployment will have **≤50 end users**, satisfying LICENSE §4 exception (i). White-label rebrand (name, logo, favicon, splash, manifests) is permitted and has been applied. Still required: keep copyright/license notices intact; do not exceed 50 end users without a commercial license; re-verify if user count grows.

**Action required from user:** if the platform ever exceeds 50 end users or is offered commercially, obtain an Open WebUI enterprise/commercial license or written permission.

## 2. Third-party dependencies

- Python deps pinned in `pyproject.toml` + `uv.lock`; npm deps in `package-lock.json`. Not exhaustively audited — run `pip-licenses`/`license-checker` equivalent during Phase 8 hardening.
- Notable: FastAPI, SQLAlchemy, Alembite, Socket.IO, SvelteKit, Tailwind v4, pyodide, `mcp` SDK (Python MCP package already a dependency — confirmed by `routers/mcp.py` imports).
- `LICENSE_HISTORY`, `LICENSE_NOTICE`, `CONTRIBUTOR_LICENSE_AGREEMENT`, `lock-licenses.py`, `requirements-licenses.json` exist — repo already tracks license compliance tooling.

## 3. Trademark/branding assets to replace (when licensed)

- `static/favicon*` (multiple sizes), `assets/upstream-banner.png`, logo components in `src/lib/components/`, `index.html`/app title, `manifest`, email templates, `README*` headers, i18n brand strings, backend `WEBUI_NAME` env default.

## 4. Open items

- [ ] Obtain written licensing determination (user action).
- [ ] Full dependency license scan (Phase 8).
- [ ] Read full LICENSE §4 exception (iii) text.
