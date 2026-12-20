# Known Issues / Risks

1. **LICENSE-BLOCKED:** White-label rebrand cannot ship publicly >50 users without Open WebUI written permission (ADR-001). User must pursue licensing.
2. **Fork divergence:** heavy custom code (channels 2442 LOC, machines, teams…) makes upstream sync hard; keep new modules isolated.
3. **Windows dev environment:** backend tests/Docker flows target Linux; expect path issues locally.
4. **Unverified inherited features:** chat/RAG/automations assumed working from code presence — must be verified end-to-end before building on them (Phase 2/5 gates).
5. **No tenant isolation today:** any multi-user deployment is single-tenant; do not expose publicly until Phase 3 lands.
