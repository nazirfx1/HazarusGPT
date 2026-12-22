# HazarusGPT Deep Rebrand — Red + Black + White

Date: 2026-12-22 · Status: approved direction (Approach A, white+red light theme)

## Intent

Apply the HazarusGPT identity — **red + black + white** — deeply across the entire
app: every surface a user sees (web UI, splash/loader, emails, PWA manifest,
authenticator issuer already done) should read as one brand, not a neutral
gray app with a red logo.

## What exists today (recon)

- `src/tailwind.css` — Tailwind v4 `@theme`. The whole neutral ramp (`base-*`)
  is generated from two per-mode seeds `--app-bg`/`--app-fg` via `color-mix`.
  Defaults are already pure: light `#ffffff/#09090b`, dark `#09090b/#ffffff`
  (`src/lib/utils/theme.ts` `DEFAULT_THEME_COLORS`). Users can override seeds
  in Settings → General (stored in `localStorage.themeColors`).
- `--color-brand-*` tokens exist (`brand-red #dc2626`, `brand-red-deep #991b1b`,
  `brand-obsidian #09090b`, `brand-graphite #18181b`, `brand-edge #27272a`,
  `brand-soft #f4f4f5`) but are used in only ~7 files. ~31 components hardcode
  `red-600`; thousands use neutral `base-*`.
- Assets: `backend/open_webui/static/{logo,favicon*,splash*,apple-touch-icon,
  web-app-manifest-*}.png`, `site.webmanifest` (`theme_color #09090b`),
  `src/app.html` splash (ring + `logo.png` + `HAZARUSGPT` wordmark),
  `src/lib/components/common/BrandLoader.svelte`, `HazarusLogo.svelte`
  (just an `<img>` of logo.png). `sharp` is in node_modules → SVG→PNG possible.
- Emails: `backend/open_webui/templates/email/base.html` already has a
  red→orange gradient bar and near-black CTA button; body copy is neutral.
- Known bug to fix in passing: `UserList.svelte` empty-state button uses
  `bg-primary` — no such utility exists (unstyled).

## Goals

1. Red becomes *the* interactive color everywhere: primary actions, links,
   focus rings, active/selected states, badges, toggles, toasts, checkboxes.
2. Surfaces stay black/white (optionally whisper-warm) — red is the accent,
   never the background flood.
3. Splash, loader, logo, favicon, PWA icons, and emails carry the same mark.
4. Dark mode reads "obsidian + red signal"; light mode "white + red signal".
5. All three modes verified: light, dark, high-contrast. User theme overrides
   (`--app-bg/--app-fg`) must keep working — brand accents must not depend on
   the neutral seeds.

## Non-goals / anti-goals

- No red-tinted gray ramps (keeps text contrast and the existing theme engine
  intact; red stays an accent, surfaces stay neutral).
- No new fonts, no layout redesign, no per-component bespoke styling beyond
  accent wiring.
- Do NOT touch LICENSE-attributed upstream logo requirements beyond recolor of
  our own assets; keep `HazarusLogo.svelte` API stable.
- Don't break `localStorage.themeColors` user overrides or `custom.css`.

## Approaches considered

- **A — Token-driven rebrand (chosen)**: define a proper `brand` color scale +
  semantic accent tokens, sweep components to use them, regenerate raster
  assets from a new SVG mark, align email/PWA colors.
- B — Accent-only pass: rejected, reads as red buttons on gray app.
- C — Bespoke theme (new type, restyled components): rejected as scope —
  that's a redesign, not a rebrand.

## Design

### Color tokens (`src/tailwind.css`)

Extend `@theme` with a full red scale + semantic aliases:

```
--color-brand-red-50…950   (Tailwind red ramp anchored on #dc2620 family)
--color-brand-ink          #0a0a0a  (true black, darker than obsidian)
--color-brand-paper        #ffffff
--color-brand-smoke        #f5f5f4  (warm-light surface)
--color-accent             var(--color-brand-red-600)   /* interactive default */
--color-accent-strong      var(--color-brand-red-700)
--color-accent-soft        color-mix(red 12%, transparent) /* tinted fills */
```

Dark-mode variants via existing `html.dark` overrides where needed.
Keep `--color-brand-*` existing names working (aliases, not renames).

### Accent sweep (frontend)

Replace hardcoded `red-600`/`red-500` and neutral interactive colors with
`accent`/`accent-strong`/`accent-soft` tokens in high-traffic surfaces:

- Buttons: primary CTA style = `bg-accent text-white` (fix `bg-primary` bug),
  hover `accent-strong`.
- Links & prose links → `accent`.
- Focus rings (`focus-visible` outlines) → `accent`.
- Active states: sidebar active chat, selected rows/checkboxes, tabs,
  segmented controls, toggles, badges, toasts (sonner), role pills.
- Selection/checkmark accents in tables (users page etc.).

Sweep strategy: targeted grep for `red-`, `blue-`(interactive uses),
`bg-primary`, hardcoded `#` hex in components → map to tokens. Neutral
`base-*` surfaces stay untouched.

### Splash / loader / logo

- New SVG mark: red rounded square/"H" monogram or wordmark "HAZARUSGPT" in
  red+black (design a simple geometric mark; keep the existing ring+glow
  choreography).
- `sharp` to rasterize: `logo.png` (512), `favicon.png/.ico/.svg`,
  `favicon-96x96`, `apple-touch-icon`, `splash.png`, `splash-dark.png`,
  `web-app-manifest-192/512` (maskable safe-zone aware).
- `site.webmanifest`: `theme_color`/`background_color` → `#0a0a0a` dark,
  keep `#ffffff` light via media if supported (else obsidian).
- Splash wordmark already `HAZARUSGPT`; recolor ring arc to brand red
  (already red — verify shade matches token).

### Email (`templates/email/base.html`)

- Top bar: solid brand red or red→deep-red gradient (drop orange).
- CTA button: `#0a0a0a` (ink) with white text — black button on white card.
- Headings stay near-black; links → brand red.

### Backend touchpoints

- `theme_color` meta in `setTheme`/app.html: dark `#0a0a0a`.
- PWA manifest generated in `main.py` uses `WEBUI_NAME` already — colors
  come from static manifest; verify install endpoint output.

## Verification

- `npm run build` clean; spot-check light/dark/high-contrast screenshots of:
  auth, chat home, sidebar, admin users (new components), settings.
- Grep audit: zero `bg-primary`, zero stray `red-600` in interactive
  components post-sweep (semantic colors like error/danger states keep
  `red-*` deliberately — danger ≠ brand).
- Email: render check of base.html gradient/button.
- Prod deploy + hard-refresh verify.

## Risks

- Token sweep touches many files → keep changes mechanical (class swaps),
  no layout changes; build catches breakage.
- PNG regeneration: maskable icon safe-zone (keep mark inside 80% circle).
- Users with saved `themeColors` overrides keep their neutrals; accents
  still apply — intended.
