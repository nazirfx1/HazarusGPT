# Admin Users Page Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild Admin → Users (`admin:users` settings tab) as a modern member directory: stat cards, refined filter bar with visible filter chips, redesigned user table with row selection, bulk actions, and a slide-over detail drawer — plus the small backend endpoints needed to support it.

**Architecture:** Frontend-only restructuring inside `src/lib/components/admin/Users/`. `UserList.svelte` becomes a thin orchestrator composing new focused components. Two new admin-only backend endpoints (`GET /users/stats`, `POST /users/bulk`) in `routers/users.py`; everything else reuses existing endpoints (`GET /users/`, `GET /users/{id}/info`, `GET /users/{id}/groups`, `GET /users/{id}/preview`, archive/restore/delete/update). Groups and Teams settings tabs are untouched.

**Tech Stack:** SvelteKit + Svelte 5 (legacy mode syntax in this codebase), TypeScript, Tailwind with the existing `base-*` theme tokens, `svelte-sonner` toasts, existing `Drawer.svelte`, `FilterMenu.svelte`, `ConfirmDialog.svelte`, `Pagination.svelte`, dayjs. Backend: FastAPI + SQLAlchemy async, pytest in `backend/tests/`.

**Spec:** This document is the spec. Design decisions are recorded per task.

## Global Constraints

- Preserve existing theme tokens (`base-0/50/100/200/400/500/600/700/800/850/900`), dark mode, and `$settings.highContrastMode` variants — no new color palette.
- All user-visible strings go through `$i18n.t()`; add keys to `src/lib/i18n/locales/en-US/translation.json` (other locales fall back to English).
- Admin-only endpoints must use `Depends(get_admin_user)`; bulk delete must reuse the tombstone logic (`DeletedUsers.record`) and the primary-admin rule.
- No new npm dependencies.
- Branch: `Dev` (project convention; AGENTS.md says feature branch but all recent work has shipped on `Dev` — confirm with user before deviating).
- Machine RAM is tight: frontend builds need `NODE_OPTIONS=--max-old-space-size=8192` and free commit headroom.

## Review Focus

Inputs the spec implies but no single task fully pins — each gets a test in the owning task:

1. **Bulk delete containing the primary admin or self** → those IDs must be skipped with a per-item error, not abort the batch. (Task 2 test)
2. **Bulk delete of admin accounts by a non-primary admin** → same 403 rule as single delete, per-item. (Task 2 test)
3. **Stats endpoint when zero users / only pending** → counts must be 0, not null. (Task 1 test)
4. **Row click vs. interactive elements** → clicking checkbox, kebab menu, role pill, or links must NOT open the drawer. (Task 5: `stopPropagation` on those controls)
5. **Selection surviving pagination/filter change** → selection clears when `page`, `query`, `roleFilter`, `groupFilter`, or `show` changes. (Task 6)
6. **Drawer opened for a user who was just deleted/archived** → drawer shows stale data gracefully or closes; delete action inside drawer refreshes the list. (Task 7)
7. **Pending user detail** → approve action available in drawer (role change user↔pending) — verify `update_user_by_id` role path sends the approval email via `schedule_account_approved` (it already does at users.py:1270).

---

### Task 1: `GET /api/v1/users/stats` — directory counters

**Files:**
- Modify: `backend/open_webui/routers/users.py`
- Modify: `backend/open_webui/models/users.py` (add `get_directory_stats` if cleaner than inline queries)
- Test: `backend/tests/test_users_stats.py`

**Interfaces:**
- Produces: `GET /api/v1/users/stats` → `{"total": int, "active_7d": int, "active_30d": int, "admins": int, "pending": int, "archived": int}` — all counts over non-deleted users; `active_7d`/`active_30d` count distinct users with `last_active_at` within window; `pending` = role `pending`; `archived` = `archived_at IS NOT NULL`.

- [ ] **Step 1: Write failing test** — pytest with the project's async DB fixture pattern (copy setup from `backend/tests/test_password_reset.py`): seed users with varied `role`, `archived_at`, `last_active_at`; call endpoint via httpx/TestClient with admin auth; assert exact counts.
- [ ] **Step 2: Run test, verify FAIL** (`pytest backend/tests/test_users_stats.py -v`).
- [ ] **Step 3: Implement** — add route before `/{user_id}` routes (path conflict: `/stats` must be registered before `/{user_id}` or FastAPI will match `stats` as an id — place it near `/deleted-users`). Single aggregate query via `func.count` + `case`/`filter`; follow existing `Users.get_users` filter conventions for archived/role.
- [ ] **Step 4: Run test, verify PASS.**
- [ ] **Step 5: Commit** `git commit -m "add admin user directory stats endpoint"`.

### Task 2: `POST /api/v1/users/bulk` — bulk actions

**Files:**
- Modify: `backend/open_webui/routers/users.py`
- Modify: `backend/open_webui/models/users.py` (Pydantic form: `UserBulkForm { action: Literal['archive','restore','delete','set_role'], user_ids: list[str] (max 200), role: str|None }`)
- Test: `backend/tests/test_users_bulk.py`

**Interfaces:**
- Produces: `POST /api/v1/users/bulk` → `{"results": [{"id": str, "ok": bool, "error": str|None}]}` — per-item outcomes; action applies to each id independently.
- Consumes: `DeletedUsers.record` (delete path), `Users.get_first_user` (primary-admin guard), `Auths.delete_auth_by_id`, `Users.update_user_by_id` (set_role/archive via existing helpers where possible).

- [ ] **Step 1: Failing tests**: bulk archive marks `archived_at`; bulk delete writes tombstone; bulk delete including self/primary-admin/non-primary-admin-deleting-admin returns per-item `ok:false` while siblings succeed; `set_role` rejects invalid role values.
- [ ] **Step 2: Verify FAIL.**
- [ ] **Step 3: Implement** — resolve `first_user` once; loop ids, wrap each in try/except collecting results; cap `user_ids` at 200 (`Field(max_length=200)`); reuse the same guards as `delete_user_by_id`/`set_user_archived` (self, first_user, admin-target-needs-primary).
- [ ] **Step 4: Verify PASS.**
- [ ] **Step 5: Commit** `"add bulk user admin endpoint"`.

### Task 3: API client helpers

**Files:**
- Modify: `src/lib/apis/users/index.ts`

**Interfaces:**
- Produces: `getUserStats(token) → Promise<UserDirectoryStats>`; `bulkUserAction(token, { action, user_ids, role? }) → Promise<BulkUserResult[]>`; exported types `UserDirectoryStats`, `UserBulkAction`, `BulkUserResult`. Follow existing `api` fetch wrapper + `getAccessToken` pattern in the file.

- [ ] **Step 1:** Add types + two functions mirroring `getDeletedUsers`/`removeDeletedUserTombstone` style (same error handling: `.catch` returning null upstream).
- [ ] **Step 2:** `npx tsc`-level sanity via `npm run check` filtered for the file, or rely on svelte-check at end of phase.
- [ ] **Step 3: Commit** `"add user stats and bulk api helpers"`.

### Task 4: `UserStats.svelte` — stat cards strip

**Files:**
- Create: `src/lib/components/admin/Users/UserStats.svelte`
- Modify: `src/lib/components/admin/Users/UserList.svelte` (render above tabs)

**Interfaces:**
- Props: `stats: UserDirectoryStats | null`, `onSelect?: (filter: {role?: string; archived?: boolean|null}) => void` — clicking a card applies the corresponding filter (pending → role='pending'; archived → show='archived'; admins → role='admin'; active_7d → no filter, tooltip explains).
- Design: 4 compact cards in a row (`grid grid-cols-2 md:grid-cols-4 gap-2`), each: big count (`text-xl font-semibold`), small label (`text-xs text-base-500`), thin top accent or icon; hover state; cards are `<button>` for the three filterable ones. Skeleton shimmer while `stats === null`. Values formatted with `toLocaleString`.

- [ ] **Step 1:** Create component with props + i18n labels.
- [ ] **Step 2:** Wire into `UserList.svelte`: fetch stats alongside `getUserList()` (parallel `Promise.all` in a `getStats()` called on mount and after mutations), pass `onSelect` that sets `roleFilter`/`show` and calls `applyFilters()`.
- [ ] **Step 3:** svelte-check clean for new file; commit `"add user directory stats strip"`.

### Task 5: `UserFilterBar.svelte` — toolbar redesign

**Files:**
- Create: `src/lib/components/admin/Users/UserFilterBar.svelte`
- Modify: `UserList.svelte` (replace inline toolbar block ~lines 267-378)

**Interfaces:**
- Props: `query` (bindable), `show`, `roleFilter`, `groupFilter`, `groups`, `orderBy`, `direction`, callbacks `onSearch`, `onFilterChange`, `onSort`, `onAddUser`; slot or prop for the Add button.
- Contents: search input (existing styling, keep `bind:this={searchInput}` ref forwarded via `bind:searchInput`), `FilterMenu` (unchanged internals), **active-filter chips** row rendered only when filters active — each chip: label + value + × button calling `onFilterChange(section, '')`; view segmented control `Active | Archived | All` (replaces the hidden `show` filter — keep `show` filter in FilterMenu too? **Decision: remove `show` from FilterMenu, segmented control owns it**); sort stays in FilterMenu.
- Keep `aria-live` result-count region and `withListFocus` search focus behavior.

- [ ] **Step 1:** Extract toolbar JSX into component with the prop interface above.
- [ ] **Step 2:** Implement chips: derive from `{roleFilter, groupFilter, show!=='active'}`; group chip shows group name (lookup in `groups`).
- [ ] **Step 3:** Wire in `UserList.svelte`; delete old toolbar markup; verify search debounce + pagination reset still work.
- [ ] **Step 4:** svelte-check; commit `"redesign user filter bar with chips and view toggle"`.

### Task 6: Table row redesign + selection

**Files:**
- Modify: `src/lib/components/admin/Users/UserList.svelte` (table markup ~lines 380-672)
- Possibly create: `src/lib/components/admin/Users/UserAvatar.svelte` if avatar markup is reused by drawer (extract only if >15 lines duplicated)

**Interfaces:**
- New state in `UserList.svelte`: `selectedIds: Set<string>` (use `SvelteSet` or plain object map — codebase uses plain JS mostly; a `Record<string, true>` is fine), `allPageSelected` derived.
- Row changes: leading checkbox column (header checkbox = select-all-on-page, indeterminate state); name cell = avatar + name + email stacked (email `text-xs text-base-500`); role pill unchanged (`roleClass`); group column: first group name + "+N" overflow chip (data: `user.group_ids` — names need lookup; `groups` list already loaded, build `groupNameById` map); last-active cell: relative time + colored presence dot (green <5min, amber <24h, grey else — compute from `last_active_at * 1000`); row gets `cursor-pointer hover:bg-base-50 dark:hover:bg-base-850/50` and `on:click` opens drawer — with `stopPropagation` on checkbox, kebab dropdown, and any inner buttons.
- Selection clears on any filter/page change (watch the reactive statement that calls `getUserList`).

- [ ] **Step 1:** Add selection state + header/row checkboxes.
- [ ] **Step 2:** Restyle cells per above; add `openDrawer(user)` stub setting `drawerUser`.
- [ ] **Step 3:** Wire row click → drawer (component arrives Task 7; until then clicking does nothing harmful — land behind the drawer task or gate with `{#if}`; **decision: implement drawer prop in same phase, Task 7 immediately follows**).
- [ ] **Step 4:** svelte-check; commit `"redesign user table rows with selection and presence"`.

### Task 7: `UserDetailDrawer.svelte` — slide-over detail panel

**Files:**
- Create: `src/lib/components/admin/Users/UserDetailDrawer.svelte`
- Modify: `UserList.svelte` (mount drawer, pass `selectedUser`-equivalent `drawerUser`)

**Interfaces:**
- Props: `user: UserGroupIdsModel | null` (the list row — has id, email, name, role, timestamps, group_ids, team_ids), `show` (bindable), `sessionUser`, `isPrimaryAdmin: boolean`, `groups`, events `onChanged` (list refresh), `onDeleted`.
- Uses `Drawer.svelte` (`show`, `onClose`, `ariaLabel`). Width ~ `w-[26rem]` via `panelStyle`/className prop — check Drawer API for width control; fallback wrap content in fixed-width div.
- Data: on open, fetch `GET /users/{id}/info` (bio, timezone, groups names, is_active) + `GET /users/{id}/groups`; chats tab reuses `UserChats.svelte` if it accepts a user id prop (verify its props first — it's in `UserList/` folder; if coupled to list context, lazy-load chats count only and link to user's chats view instead — **decision point at implementation: prefer reuse, fallback to info-only**).
- Sections: header (large avatar via `/users/{id}/profile/image`, name, email, role pill, archived badge); facts grid (Joined, Last active, Timezone, Auth/provider if present in `oauth` field — check `UserModel` exposes it); Groups chips; Actions list: Edit (opens existing `EditUserModal` with this user), Change role (admin/user/pending — pending triggers approval email server-side), Archive/Restore, Reset password (only if existing endpoint — `POST /users/{id}/update` with password; **decision: include "Send password reset" only if a forgot-password-for-user flow exists, else skip**), Delete (ConfirmDialog; hidden for self/primary-admin target; hidden on admin rows unless `isPrimaryAdmin`).
- Footer: "View chats" link if feasible.

- [ ] **Step 1:** Read `Drawer.svelte` + `UserChats.svelte` props; write component skeleton with header + facts.
- [ ] **Step 2:** Add actions wiring to existing handlers (`archiveUserHandler`, delete flow, `EditUserModal`).
- [ ] **Step 3:** Add groups fetch + chips; optional chats section.
- [ ] **Step 4:** svelte-check; commit `"add user detail drawer"`.

### Task 8: `BulkActionBar.svelte` + bulk wiring

**Files:**
- Create: `src/lib/components/admin/Users/BulkActionBar.svelte`
- Modify: `UserList.svelte`, `DeletedUsersList.svelte` untouched

**Interfaces:**
- Props: `count: number`, `selectedIds: string[]`, callbacks `onArchive`, `onDelete`, `onSetRole(role)`, `onClear`. Renders a floating bar (fixed bottom center, `bg-base-900 text-base-0 dark:bg-base-100 dark:text-base-900` pill style or match theme) visible when `count > 0`: "{count} selected", buttons Archive, Delete (ConfirmDialog listing count), role dropdown (Admin/User/Pending), Clear (×).
- `UserList.svelte`: implement `bulkAction(action, role?)` calling `bulkUserAction`, toast summary ("12 archived, 1 failed"), clear selection, `getUserList()` + `getStats()` refresh. Delete confirm dialog copy mentions tombstones.
- Primary-admin rule is enforced server-side per item; surface per-item failures in toast.

- [ ] **Step 1:** Create component.
- [ ] **Step 2:** Wire handlers + confirm dialog in `UserList.svelte`.
- [ ] **Step 3:** svelte-check; commit `"add bulk user actions"`.

### Task 9: Polish — empty states, skeletons, i18n, a11y

**Files:**
- Modify: `UserList.svelte`, `DeletedUsersList.svelte` (match new toolbar style minimally), `src/lib/i18n/locales/en-US/translation.json`
- Create (only if needed): `src/lib/components/admin/Users/UserRowSkeleton.svelte` or inline skeleton rows

- [ ] **Step 1:** Empty states per filter combo: icon + title + hint + CTA (e.g., pending-empty → "No pending users", archived-empty → "No archived users").
- [ ] **Step 2:** Replace spinner-only loading with 5 skeleton rows matching new row height.
- [ ] **Step 3:** Add all new i18n keys; grep for hardcoded strings in new components.
- [ ] **Step 4:** Keyboard/a11y pass: drawer focus trap (Drawer may already handle), checkbox labels, chip remove buttons `aria-label`, row `aria-selected` when selected.
- [ ] **Step 5:** svelte-check clean on touched files; commit `"polish users directory ui"`.

### Task 10: Build, deploy, verify

- [ ] **Step 1:** `pytest backend/tests/test_users_stats.py backend/tests/test_users_bulk.py -v` all pass.
- [ ] **Step 2:** `NODE_OPTIONS=--max-old-space-size=8192 npm run build` succeeds.
- [ ] **Step 3:** Rebuild backend image `docker build -f Dockerfile.backend-test -t hazarus-backend-test:latest .`; recreate `hazarus-test` with `MSYS_NO_PATHCONV=1` and env file `%TEMP%\hazarus-test.env`.
- [ ] **Step 4:** Verify prod: stats endpoint 200 with admin token (or via UI), bulk action on a test user, drawer opens, dark + high-contrast modes.
- [ ] **Step 5:** Push `Dev`; report.

## Self-Review Notes

- Spec coverage: stats ✓(T1,T4), filter chips/view toggle ✓(T5), row redesign+selection ✓(T6), drawer ✓(T7), bulk ✓(T2,T8), polish ✓(T9), deploy ✓(T10). Groups/Teams untouched by design.
- Type consistency: `UserDirectoryStats`, `UserBulkAction`, `BulkUserResult` defined in T3, consumed T4/T8. `isPrimaryAdmin` prop name consistent T7/T8 (sourced from `$user.is_primary_admin` added in commit `a3dec8d45`).
- Open decision flagged inline: UserChats reuse vs. fallback (T7 step 1).
