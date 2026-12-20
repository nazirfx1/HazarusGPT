# Known Issues / Risks

1. **LICENSE LIMIT:** Rebrand applied under §4 ≤50-end-user exception. Exceeding 50 users or commercial distribution requires an Open WebUI license — user confirmed current scope is under threshold.
1b. **i18n strings:** ~44 en-US strings still say "Open WebUI" (settings descriptions etc.) — deferred; product name in chrome now shows "Hazarus" via WEBUI_NAME.
1c. **svelte-check baseline:** `npm run check` reports ~5,565 pre-existing errors across 328 files (upstream tech debt). New changes introduce zero new errors; do not treat baseline as green until a dedicated cleanup.
2. **Fork divergence:** heavy custom code (channels 2442 LOC, machines, teams…) makes upstream sync hard; keep new modules isolated.
3. **Windows dev environment:** no local Python env (Python 3.14 vs required <3.13; no uv). Backend verified via `Dockerfile.backend-test` slim image — full app boots, migrations run, all new endpoints smoke-tested. Frontend verified via svelte-check (zero new errors vs 5,565-error baseline).
4. **Unverified inherited features:** chat/RAG/automations assumed working from code presence — must be verified end-to-end (Phase 2/5 gates).
5. **No tenant isolation today:** single-tenant + team sharing only; do not expose multi-org data until Phase 3 tenant scoping lands (see MULTI_TENANCY.md).
6. ~~New modules need runtime verification~~ **RESOLVED 2026-12-20:** verified under `hazarus-backend-test` image (slim deps): migration b7e4a9c2f1d8 applied, agents/billing/marketplace endpoints exercised incl. review gate, install idempotency, usage idempotency, auth 401s. Fixed during verification: `metadata` reserved column name, `list` method shadowing builtin in class-body annotations, async admin-check misuse, install NULL-team idempotency.
7. **Agent execution depth:** `POST /agents/{id}/execute` creates a chat seeded with agent config — the agent's tools/instructions are payload for the chat pipeline; deep multi-step agent orchestration via utils/agents/runner.py not yet wired.
8. **Billing is metering-only:** no payment gateway; plan changes recorded but not charged (by design, ADR-006). Usage metering IS wired: `log_model_usage` records a `chat` event per model call (all paths: streaming, non-streaming, background) and agent `/execute` records `agent_execution`. Plan quota enforcement is NOT yet implemented — events are recorded but nothing blocks on quota limits.
9. **Marketplace install** records the install but does not yet clone resource instances — resource-level install flows pending.
