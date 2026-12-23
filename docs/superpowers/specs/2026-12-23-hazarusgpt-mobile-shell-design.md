# HazarusGPT Mobile Shell — Design

Date: 2026-12-23 · Status: proposed

## Intent

On viewports < 768px (`mobile` store), HazarusGPT should feel like a different,
mobile-native app — not the desktop UI shrunk. The user asked for a dramatic,
visible difference: card-based workspace, redesigned settings and admin,
dedicated mobile components throughout.

## Why

Phase 1–5 polish (sheets, safe-area, haptics, pull-to-refresh) is live but
invisible at a glance. Users on phones still get dense desktop tables, a
settings modal built for wide screens, and a popover model picker.

## Goals

- Every major surface has a mobile-first presentation at <768px.
- Workspace sections (Agents, Knowledge, Models, Prompts, Skills, Tools,
  Marketplace, MCP, Billing, Tenants) render as card lists, not tables.
- Settings opens as a full-screen mobile page with grouped list rows +
  chevrons (iOS Settings pattern) instead of the desktop modal grid.
- Admin settings/users render as stacked cards/sections on mobile.
- Model picker becomes a bottom sheet with search + recents.
- Composer becomes a floating pill with a `+` action sheet.
- Chat list rows get ChatGPT-style treatment (already partially done).

## Non-goals

- Desktop (>768px) must remain pixel-identical — all changes gate on `$mobile`.
- No separate URL tree (`/m/...`): deep links, `?settings=` params, and chat
  URLs keep working; the shell swaps presentation inside existing routes.
- No new backend endpoints; reuse existing APIs.
- No bottom tab bar (drawer pattern kept, per ChatGPT reference).
- Native app / Capacitor wrapper is out of scope.

## Anti-goals

- A mobile UI that hides features users need (admin must remain usable).
- Breaking desktop regressions to ship mobile faster.
- Two divergent codebases for the same feature where a shared component
  can serve both.

## Approaches considered

1. **Mobile skin layer** — CSS/component variants inside existing components
   keyed on `$mobile`. Cheapest, but produces "desktop UI in disguise" and
   was rejected by the user as not different enough.
2. **Separate `/m/` route tree** — fully independent mobile app. Cleanest
   separation but doubles every feature's maintenance; deep links break;
   rejected on cost.
3. **Mobile shell swap (chosen)** — a dedicated `src/lib/components/mobile/`
   component layer. Routes/layouts check `$mobile` and render mobile
   components; leaf presentational pieces that are already responsive are
   reused. One codebase, clear mobile ownership, desktop untouched.

## Design

### Shell

- `MobileTopBar` replaces `Navbar` content on mobile: hamburger, wordmark or
  screen title, new-chat, search. Already partially exists — formalize.
- `MobileSheet` — generalized bottom-sheet primitive (built on the
  `mobileSheet` Modal work) reused by model picker, attach menu, action
  sheets, confirmations.
- `MobileListRow` / `MobileCard` / `MobileSection` primitives for consistent
  list UIs.

### Workspace

Each workspace section gets a `Mobile*.svelte` list view:

| Section | Mobile treatment |
|---|---|
| Agents | Card per agent: avatar, name, model badge, status dot, tap → detail sheet |
| Knowledge | Card per KB: name, doc count, status; tap → file list sheet |
| Models | Card per model: name, provider icon, params; tap → actions sheet |
| Prompts | Card per prompt: title, snippet, tap → edit sheet |
| Skills/Tools | Same card pattern with icon + description |
| Marketplace | Card grid 1-col with install button |
| MCP Hub | Card per server: status, tools count |
| Billing/Tenants | Stacked summary cards + list rows |

Detail/edit interactions become bottom sheets or full-screen mobile pages,
not side panels.

### Settings

- `MobileSettingsPage` — full-screen route-style view (still inside the
  shell) with iOS-style grouped lists: section headers, rows with icon +
  label + current value + chevron.
- Each settings tab renders a mobile form variant: full-width fields,
  native-feeling toggles, sticky save bar.
- Entry point: user menu → Settings opens the mobile page on mobile.

### Admin

- Admin settings tabs reuse `AdminSettingSection/Row` but get a mobile
  layout mode (stacked, full-width inputs, sticky save).
- Admin users list → card rows (avatar, name, role badge, status) with
  action sheet on tap.
- Admin index → card grid of sections.

### Pickers & composer

- `Selector.svelte` model picker → `MobileSheet` variant: search field,
  "Recent" section, model cards with provider icon + check on selected.
- `MessageInput` mobile mode → floating pill composer: `+` button opens
  attach action sheet (camera/photos/files/voice), textarea autosizes to
  ~4 lines, single send/mic button swaps by state.

### Chat

- Chat rows already mobile-styled; add relative timestamps + pin indicator.
- Message bubbles get mobile spacing pass; code blocks get horizontal
  scroll + copy button prominence.

## Constraints

- `$mobile` store (`window.innerWidth < 768`) is the single gate; components
  must also handle resize across the breakpoint without state corruption.
- All mobile components live under `src/lib/components/mobile/` (new dir)
  except tiny inline `class:` mobile variants.
- i18n: reuse existing keys where possible; new strings go through i18next.
- Touch targets ≥ 44px; respect `env(safe-area-inset-*)`.
- No `window`/`document` access during SSR — guard with `onMount`/`browser`.

## Rollout

1. Primitives (`MobileSheet`, `MobileCard`, `MobileListRow`, `MobileTopBar`).
2. Workspace sections (highest visual impact, self-contained lists).
3. Settings mobile page.
4. Admin mobile layouts.
5. Model picker sheet + composer pill.
6. QA pass at 360/390/430px, light/dark, then build + deploy.

Each step is independently committable; desktop is never touched.
