# Known Issues / Risks

1. **LICENSE LIMIT:** Rebrand applied under §4 ≤50-end-user exception. Exceeding 50 users or commercial distribution requires an Open WebUI license — user confirmed current scope is under threshold.
1b. **i18n strings:** ~44 en-US strings still say "Open WebUI" (settings descriptions etc.) — deferred; product name in chrome now shows "Hazarus" via WEBUI_NAME.
1c. **svelte-check baseline:** `npm run check` reports ~5,565 pre-existing errors across 328 files (upstream tech debt). New changes introduce zero new errors; do not treat baseline as green until a dedicated cleanup.
2. **Fork divergence:** heavy custom code (channels 2442 LOC, machines, teams…) makes upstream sync hard; keep new modules isolated.
3. **Windows dev environment:** backend tests/Docker flows target Linux; expect path issues locally.
4. **Unverified inherited features:** chat/RAG/automations assumed working from code presence — must be verified end-to-end before building on them (Phase 2/5 gates).
5. **No tenant isolation today:** any multi-user deployment is single-tenant; do not expose publicly until Phase 3 lands.
