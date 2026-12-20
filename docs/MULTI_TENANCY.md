# Multi-Tenancy Architecture (Hazarus AIE)

## Current state (honest assessment)

The codebase is **single-tenant with team-level sharing**, not fully multi-tenant:

- `team` / `team_member` — organizational grouping with roles (`member`, `owner`), hierarchy (`parent_id`), privacy, and per-resource permissions JSON. This is the Organization Hub primitive.
- `access_grant` — fine-grained ABAC: any resource can be shared to users/groups/teams/anyone with read/write.
- **No `tenant_id` column exists on core resources** (chats, files, knowledge, agents have `team_id` only where added: `agent.team_id`).
- No Postgres RLS policies.

## Tenant model decision (ADR-003)

Tenancy is enforced at the **authorization layer**, not the DB layer:

1. A "tenant" = a `team` (organization). Personal scope = resources with `team_id IS NULL` owned by the user.
2. New Hazarus resources carry `team_id` (agents do; billing subscriptions use `owner_type='team'`).
3. Access checks go through `Teams.can_see_team` / `is_team_owner` and `access_grant` — server-side only.

## Isolation guarantees today

| Boundary | Mechanism | Status |
|---|---|---|
| User ↔ user | `user_id` ownership checks in every router | ✅ enforced |
| Team ↔ team | `can_see_team`, `is_team_owner`, member scoping | ✅ enforced for team resources |
| Resource ↔ team | `access_grant` principal checks | ✅ for granted resources |
| Tenant-wide data isolation (all resources of org A invisible to org B) | — | ❌ not implemented; resources are user-owned with optional team sharing |

## Path to full tenant isolation (Phase 3 completion)

1. Add `tenant_id` (= team id of the owning org, NULL = personal) to: `chat`, `file`, `knowledge`, `note`, `folder`, `agent` (done), `workflow`, `marketplace_install`.
2. Central helper `tenant_scope(user)` returning allowed tenant ids; apply in list/get queries.
3. Postgres RLS as defense-in-depth for dedicated enterprise deployments (documented pathway; not required for SQLite dev).
4. Isolation test suite: cross-tenant chat/document/agent/MCP/billing access must 403 — release-blocking.

## Dedicated enterprise deployments

Run one compose stack per enterprise customer (separate DB + volumes) — supported today via `docker-compose.prod.yaml` with distinct env. This is the recommended isolation model until Phase 3 tenant scoping lands.
