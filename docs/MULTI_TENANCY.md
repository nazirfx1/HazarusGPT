# Multi-Tenancy Architecture (Hazarus AIE)

## Current state (honest assessment)

The codebase is **single-tenant with team-level sharing**, not fully multi-tenant:

- `team` / `team_member` — organizational grouping with roles (`member`, `owner`), hierarchy (`parent_id`), privacy, and per-resource permissions JSON. This is the Organization Hub primitive.
- `tenant` / `tenant_member` — top-level organization entity with roles (`owner`, `admin`, `member`) — landed 2026-12-22 (see below).
- `access_grant` — fine-grained ABAC: any resource can be shared to users/groups/teams/anyone with read/write.
- `tenant_id` exists on `agent` (reference implementation); `team_id` exists on agents; other core resources (chats, files, knowledge, notes, folders) have no tenant column yet.
- No Postgres RLS policies.

## Tenant model decision (ADR-003)

Tenancy is enforced at the **authorization layer**, not the DB layer:

1. `tenant` + `tenant_member` are first-class tables (migration `f6a7b8c9d0e1`): a tenant is the top-level organization, above `team`s. Roles: `owner` / `admin` / `member`. API: `/api/v1/tenants/*`; UI: `/workspace/tenants` (Org Hub).
2. Tenant-owned resources carry a nullable `tenant_id` (NULL = personal scope). `agent` is the reference implementation: `agent.tenant_id` column (`c3d4e5f6a7b8`), `tenant` visibility shares the agent with tenant members, membership is enforced at create (`Tenants.is_member`) and access (`_can_access` in `routers/agents.py`).
3. Billing: tenant subscriptions resolve via `Billing.resolve_owner` (`owner_type='tenant'`), managed by tenant owners/admins.
4. Remaining resources (`chat`, `file`, `knowledge`, `note`, `folder`, `workflow`, `marketplace_install`) opt in per-resource following the agent pattern.

## Isolation guarantees today

| Boundary | Mechanism | Status |
|---|---|---|
| User ↔ user | `user_id` ownership checks in every router | ✅ enforced |
| Team ↔ team | `can_see_team`, `is_team_owner`, member scoping | ✅ enforced for team resources |
| Resource ↔ team | `access_grant` principal checks | ✅ for granted resources |
| Tenant ↔ tenant member | `Tenants.is_member`/`is_admin`, router checks on `/tenants/*` | ✅ enforced |
| Tenant-scoped agent ↔ tenant | `agent.tenant_id` + `tenant` visibility; member-only create/access | ✅ enforced (agent only) |
| Tenant-wide data isolation (all resources of org A invisible to org B) | — | 🟡 partial: agents only; other resources still user-owned |

## Path to full tenant isolation (Phase 3 completion)

1. ~~Add `tenant_id` to `agent`~~ ✅ done (`c3d4e5f6a7b8`). Remaining: `chat`, `file`, `knowledge`, `note`, `folder`, `workflow`, `marketplace_install` — follow the agent pattern (nullable column, create-time membership check, visibility or list-scope clause).
2. ~~Central helper returning allowed tenant ids~~ ✅ `Tenants.tenant_ids_for_user(user_id)` — consumed by `routers/agents.py`; reuse in each resource's list/get queries.
3. Postgres RLS as defense-in-depth for dedicated enterprise deployments (documented pathway; not required for SQLite dev).
4. Isolation test suite: `backend/tests/test_tenants.py` covers membership, roles, billing resolution, and agent cross-tenant scoping (10 tests). Extend per-resource as `tenant_id` lands — release-blocking for org-wide claims.

## Dedicated enterprise deployments

Run one compose stack per enterprise customer (separate DB + volumes) — supported today via `deploy/docker-compose.prod.yaml` with distinct env. This is the recommended isolation model until Phase 3 tenant scoping lands.
