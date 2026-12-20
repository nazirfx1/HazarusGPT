# Hazarus AIE — Phase 1: Design Tokens & Branding Foundation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Introduce the Hazarus red/black/white design token system and brand asset seam into the existing SvelteKit/Tailwind v4 theme, without removing Open WebUI branding (license-gated per ADR-001).

**Architecture:** Extend `src/tailwind.css` `@theme`/`@layer theme` with `--brand-*` tokens and Hazarus seed values for `--app-bg`/`--app-fg`; sweep literal color utilities to brand tokens; add a `HazarusLogo.svelte` component and `static/hazarus/` asset directory. All changes additive — no existing route or component is deleted.

**Tech Stack:** SvelteKit, Svelte 5, Tailwind CSS v4 (`@theme`), TypeScript, Vitest.

**Spec:** `docs/IMPLEMENTATION_ROADMAP.md` Phase 1; `docs/ARCHITECTURAL_DECISIONS.md` ADR-001/002; brand values from directive §4.1.

## Global Constraints

- Branch `Dev` only; pre-push hook enforces it.
- Do NOT remove/alter existing Open WebUI branding assets (`static/favicon.png`, `static/BRANDING.md` scope, logo in `auth/+page.svelte`) — LICENSE §4. New Hazarus assets live in `static/hazarus/`.
- Brand colors (exact): Hazarus Red `#DC2626`, Deep Red `#991B1B`, Obsidian `#09090B`, Graphite `#18181B`, Border Gray `#27272A`, White `#FFFFFF`, Soft White `#F4F4F5`.
- Semantic colors (success/warning/error) stay neutral — do NOT map them to brand red.
- Every task ends green: `npm run check` must pass; run `npm run test:frontend` before the final commit.
- No new npm dependencies.

## Review Focus

- Hardcoded `blue-*`/`gray-*` utilities in components that bypass the token system will not re-theme — Task 4 sweeps known offenders; unknown ones are acceptable for Phase 1 (tracked in KNOWN_ISSUES).
- `color-mix` seed math: wrong `--app-bg`/`--app-fg` pairing makes the whole `base-*` scale collapse — Task 2's contrast check catches this.
- `.dark` class strategy: theme is class-based (`html.dark`); seeds must be set for both `html` and `html.dark`.
- High-contrast mode (`html.high-contrast` custom variant) must not break — verify in Task 5 QA.

---

### Task 1: Brand token definitions in `src/tailwind.css`

**Files:**
- Modify: `src/tailwind.css`

**Interfaces:**
- Produces CSS custom properties consumed by all later tasks:
  - `--brand-red: #DC2626`, `--brand-red-deep: #991B1B`
  - `--brand-obsidian: #09090B`, `--brand-graphite: #18181B`, `--brand-edge: #27272A`
  - `--brand-white: #FFFFFF`, `--brand-soft: #F4F4F5`
  - Tailwind color utilities `--color-brand-*` under `@theme` so `bg-brand-red` etc. work.

- [ ] **Step 1: Add brand tokens**

In `@theme` block (after line 33's closing of the gray scale), add:

```css
--color-brand-red: #dc2626;
--color-brand-red-deep: #991b1b;
--color-brand-obsidian: #09090b;
--color-brand-graphite: #18181b;
--color-brand-edge: #27272a;
--color-brand-soft: #f4f4f5;
```

- [ ] **Step 2: Add Hazarus theme seeds**

In `@layer theme`, extend the `html:not(.dark)` and `html.dark` blocks to set brand seeds **without breaking the existing color-mix fallback logic**:

```css
html:not(.dark) {
	--app-bg: #ffffff;
	--app-fg: #09090b;
	/* existing --app-base-* mixes unchanged */
}
html.dark {
	--app-bg: #09090b;
	--app-fg: #ffffff;
}
```

(Note: verify current seed behavior first — if `--app-bg`/`--app-fg` are currently unset and `base-*` falls back to grays, setting them changes the whole app's neutrals to the Hazarus warm/cool neutral pair. That IS the intended rebrand; confirm visually in Task 5.)

- [ ] **Step 3: Typecheck**

Run: `npm run check`
Expected: PASS (CSS-only change; svelte-check unaffected but must stay green)

- [ ] **Step 4: Commit**

```bash
git add src/tailwind.css
git commit -m "Add Hazarus brand tokens and theme seeds"
```

---

### Task 2: Verify theme scale integrity

**Files:**
- Test: `src/tailwind.css` (manual + computed-style check)

**Interfaces:**
- Consumes: Task 1 tokens.

- [ ] **Step 1: Start dev server**

Run: `npm run dev` (background)

- [ ] **Step 2: Verify `base-*` scale resolves**

Open app, inspect `document.documentElement` computed styles for `--app-base-0`, `--app-base-500`, `--app-base-1000` in both light and dark mode (toggle theme). Expected: valid colors, no `unset`/invalid mix results; dark mode bg ≈ `#09090b`-derived, light ≈ white-derived.

- [ ] **Step 3: Contrast spot-check**

Body text (`text-base-700` on `bg-base-0`) must meet ~4.5:1 in both themes. If the obsidian seed produces washed-out dark surfaces, adjust `--app-bg` seed (not the mix math).

- [ ] **Step 4: Commit any seed corrections**

```bash
git add src/tailwind.css
git commit -m "Tune Hazarus theme seeds for contrast"
```

---

### Task 3: Brand asset seam — `HazarusLogo` component + assets dir

**Files:**
- Create: `src/lib/components/common/HazarusLogo.svelte`
- Create: `static/hazarus/` (assets land here later; create `.gitkeep`)
- Modify: `src/lib/stores/index.ts` (only if a brand-name store already exists there — check first; otherwise skip store changes)

**Interfaces:**
- Produces: `<HazarusLogo size={...} />` Svelte component rendering the Hazarus mark (SVG inline, red/black/white). Props: `size: number` (default 32), `variant: 'mark' | 'full'` (default 'mark').
- Does NOT replace existing Open WebUI logo usages yet — those sites get a one-line swap in a later gated task.

- [ ] **Step 1: Create `static/hazarus/.gitkeep`**

- [ ] **Step 2: Implement `HazarusLogo.svelte`**

Minimal inline SVG mark (geometric "H" monogram in brand red on transparent), sized via `width`/`height` props, `aria-label="Hazarus"`, `role="img"`. Follow conventions of existing components in `src/lib/components/common/` (check 1–2 for prop/style patterns first).

- [ ] **Step 3: Typecheck**

Run: `npm run check` — expected PASS.

- [ ] **Step 4: Commit**

```bash
git add src/lib/components/common/HazarusLogo.svelte static/hazarus/.gitkeep
git commit -m "Add HazarusLogo component and brand asset directory"
```

---

### Task 4: Literal-color sweep (known offenders)

**Files:**
- Modify: `src/tailwind.css` (checkbox `blue-600`, `focus:ring-blue-500` at ~lines 197–226)
- Modify: any component found by grep with hardcoded brand-conflicting accents — known candidates: search `src/` for `blue-600`, `blue-500`, `indigo-`, `#3b82f6`.

**Interfaces:**
- Consumes: `--color-brand-*` utilities from Task 1.

- [ ] **Step 1: Grep for offenders**

Run: `grep -rn "blue-[0-9]\|indigo-\|#3b82f6\|#2563eb" src/ --include="*.svelte" --include="*.css" | grep -v node_modules`

- [ ] **Step 2: Replace interactive accents with brand tokens**

Checkbox checked state, focus rings, primary buttons/links → `brand-red`/`brand-red-deep`. Do NOT touch semantic status colors (success green, warning amber, error — error may map to `brand-red-deep` only if it reads as error red, verify visually).

- [ ] **Step 3: Typecheck + visual spot-check**

Run: `npm run check`; eyeball checkbox + one primary button in both themes.

- [ ] **Step 4: Commit**

```bash
git add -A
git commit -m "Replace literal accent colors with Hazarus brand tokens"
```

---

### Task 5: QA gate & docs update

**Files:**
- Modify: `docs/PROGRESS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/KNOWN_ISSUES.md`

- [ ] **Step 1: Full frontend checks**

Run: `npm run check && npm run test:frontend`
Expected: all green.

- [ ] **Step 2: Visual QA checklist**

Both themes, desktop + mobile viewport: login page renders (Open WebUI logo still present — correct per license), sidebar legible, primary actions show red accent, no broken contrast, high-contrast mode unaffected.

- [ ] **Step 3: Update docs** — mark Phase 1 tasks done in PROGRESS.md; log any unthemed leftovers in KNOWN_ISSUES.md.

- [ ] **Step 4: Commit**

```bash
git add docs/
git commit -m "Phase 1 complete: Hazarus design tokens verified"
```

## Self-Review Notes

- Spec coverage: Phase 1 roadmap items mapped to Tasks 1–5. Logo/favicon/title *replacement* intentionally excluded (ADR-001 license gate) — Task 3 builds the seam only.
- Type consistency: `--color-brand-*` (Tailwind utilities) vs `--brand-*` raw vars — plan uses `--color-brand-*` in `@theme` so `bg-brand-red` works; raw hex values documented for non-Tailwind contexts.
- Known limitation carried forward: full brand sweep of every literal color is best-effort; leftovers logged, not blocking.
