# StudyMate design system (Apple / iOS / macOS look)

Living gallery: run the app and open **/design** (every component, light + dark, icon grid).

## Principles
- One accent (system blue). Colour elsewhere = semantic (success/warning/danger) or subject colour (Apple system colours).
- Surfaces: page `bg-bg`, cards/rows `bg-surface`, nested/inputs `bg-fill`/`bg-surface-2`. Chrome (sidebar, toolbars, tab bar) = translucent `material-chrome`.
- Hairline separators (`border-separator`, 0.5px via `hairline-*`), soft layered shadows, radii 8/12/16/20.
- Never hard-code hex. Use tokens; they swap for dark mode automatically (`<html data-resolved-theme="dark">`). Avoid `dark:` except for rare one-offs.
- Type: use the iOS text styles below; Vietnamese copy; Chinese falls back to PingFang TC / Noto Sans TC.

## Tokens (src/index.css, Tailwind v4 `@theme static`)
| Purpose | Utilities (bg-/text-/border-/ring-) | Light / Dark |
|---|---|---|
| App background | `bg` | #F5F5F7 / #000 |
| Card, row, sheet | `surface` | #fff / #1C1C1E |
| Nested, input bg | `surface-2`, `surface-3` | #F2F2F7,#E5E5EA / #2C2C2E,#3A3A3C |
| Popover/modal | `elevated` | #fff / #2C2C2E |
| Text | `label` (primary), `label-2`, `label-3`, `label-4` | #1D1D1F, #6E6E73, #8E8E93, #C7C7CC / #F5F5F7, #A1A1A6, #78787D, #48484A |
| Lines | `separator`, `separator-strong` | rgba hairlines |
| Fills (hover/pressed/segmented bg) | `fill`, `fill-2`, `fill-3` | rgba(120,120,128,.12/.18/.26) / .24/.32/.42 |
| Accent | `accent`, `accent-hover`, `accent-tint` (12% bg), `accent-text` (accent AS TEXT, AA-safe), `on-accent` | #007AFF / #0A84FF |
| Semantic | `success`, `warning`, `danger` (+ `-text` variants for text) | systemGreen/Orange/Red |
| System colours | `sys-blue green orange purple pink teal indigo brown red yellow gray`, each with `sys-X-text` | Apple palette, dark variants |
| Radii | `rounded-sm`8 `md`10 `lg`12 `xl`16 `2xl`20 `3xl`28 | |
| Shadows | `shadow-xs sm md lg xl` | heavier in dark |
| Type scale | `text-large-title`34 `text-title`28 `text-title-2`22 `text-headline`17(+font-semibold) `text-callout`16 `text-body`15 `text-subhead`/`text-footnote`13 `text-caption`12 | |
| Fonts | `font-sans` (SF → Inter → PingFang/Noto TC), `font-mono` (SF Mono) | |
| Motion | `animate-fade-up fade-in pop-in sheet-in slide-in-right`, easing `--ease-spring`; reduced-motion honoured globally | |
| Utilities | `material`, `material-thick`, `material-chrome`, `hairline`, `hairline-t/b/l/r`, `pb-safe`, `thin-scrollbar` | |

Tint recipes: `bg-sys-blue/12 text-sys-blue-text`, `bg-danger/10 text-danger-text`.
Focus ring: global 2px accent @45% on `:focus-visible`; fields use a 3px accent glow. Selection colour = accent @28%.

### Removed (final review)
The legacy paper/ink alias tokens (`paper*`, `rule*`, `ink*`, `accent-soft`, `--shadow-color`), the `ri-*` Remixicon aliases and CDN link, and the `NavSidebar` / `AppBackground` stubs are gone. `rounded-sm` stays 8px. Do not reintroduce them.

## Components (`import { … } from "../components/ui"`)
- `Icon` `<Icon name="trash" size={18} filled? />` — 57 stroke icons (see /design). `ICON_NAMES` lists all.
- `Button` `variant` primary|tinted|gray|plain|destructive|destructive-plain, `size` sm|md|lg, `icon`, `iconRight`, `loading`, `fullWidth`, `as={Link}`. `IconButton` `icon label(required) variant plain|tinted|gray|primary|danger size`.
- `SegmentedControl` `options=[{value,label,icon?,ariaLabel?,count?}] value onChange size sm|md fullWidth stacked` (sliding thumb, arrow keys; 44px tall on phones, 28/32px from `sm`; each segment has an extended hit area).
- `Switch` `checked onChange label`.
- `Card` (`padded`, `interactive`, `as`), `GroupedList` (`header`,`footer`) + `ListRow` (`icon iconTint title subtitle detail trailing chevron selected destructive wrap onClick as`). Hairlines between rows are automatic.
- `Modal` (no empty body wrapper when there are no children) `open onClose title description footer size sm|md|lg|xl dismissible bare fullHeight` — centered on desktop, bottom sheet on phones, blur backdrop, focus trap/restore, Esc. Mark the initial focus with `data-autofocus`.
- `ConfirmDialog` `open title message subject confirmLabel cancelLabel destructive loading error onConfirm onCancel` — iOS-style alert (centered card / phone bottom sheet). Use for EVERY delete/confirm; destructive focuses Huỷ first, `subject` = quoted 2-line-clamped name, `error` shows inside. `Modal` also has `hideClose`, `role`, `animation`; nested modals are supported (only the top one handles Esc/Tab) and auto-focus draws no ring unless the user then uses the keyboard.
- `Popover` `anchor(element|ref) onClose placement className aria-*` (portal, flips, clamps, moves focus in and back to the trigger, Esc, Tab wrap, arrow keys in `Menu`; use `onClick={e=>setAnchor(e.currentTarget)}`), `Menu` `anchor onClose items=[{label,icon,onClick,destructive}|"separator"]`.
- `Tooltip` `label side`. `Badge` `tone gray|accent|success|warning|danger|<sys colour> dot` (forwards `title`/`aria-*`/`className`).
- `ProgressBar` `value(0-100, omit = indeterminate) tone`, `Spinner` `size`.
- `TextField`, `SearchField`, `TextArea`, `Select` (all: `label hint error`, native select) and `Field` wrapper.
- `EmptyState` `icon title description action compact`, `SectionHeader` `title subtitle action variant title|label`, `Toolbar` `title subtitle leading trailing sticky`, `SidebarItem` `to|onClick icon|dot color label badge active collapsed`, `Banner` `tone danger|warning|success|info` (use instead of red/accent error paragraphs).
- `ToastProvider` (mounted in App) + `useToast()` → `toast.success|error|warning|info(title, description?)`.

## Layout
- `components/layout/AppShell.jsx` is the route layout in App.jsx (all routes live inside it): macOS source-list sidebar (translucent, collapsible to a rail; auto-rail on `/transcribe*`, choice stored in localStorage `sidebar-collapsed`), mobile top bar + iOS bottom tab bar, theme switch in the sidebar footer. Do not render your own nav/theme toggle. Skip link (`#main`), per-route `document.title`, safe-area top/bottom insets on phones. Unknown URLs render `NotFoundPage`. **`/design` exists only in `npm run dev` or a build with `VITE_SHOW_DESIGN=1`** (the screenshot harness sets it); production builds neither route nor bundle it.
- `components/layout/PageShell.jsx` — wrap each page: `<PageShell title subtitle eyebrow actions width="narrow|default|wide|full" leftPanel rightPanel leftWidth rightWidth flush fill>`. Side panels are sticky full-height columns on lg and stack on mobile. `rightFrom="xl"` (+ an `xl:`-prefixed `rightWidth`) keeps the right panel stacked under the content below 1280px: used by Transcribe so the 3-column workspace is not squeezed at 1024px. `PageHeader` is exported if you need the header alone.
- `ThemeToggle` (Sáng/Tự động/Tối segmented, or `variant="icon"`); `useTheme()` now also returns `theme` (null|light|dark) and `setTheme`. Storage key `theme` unchanged. `?theme=dark|light|auto` in the URL forces a theme (stored like the toggle).
- `utils/subjectColors.js` → `colorForSubject(id)` returns `{name,bg,text,dot,solid}` using Apple system colours (same shape as before plus `name`/`solid`).

## Screenshot harness
```
cd frontend
node scripts/shots.mjs                          # all routes x light/dark x desktop(1440x900)/mobile(390x844)
node scripts/shots.mjs --routes manage,qa --modes dark --sizes mobile
node scripts/shots.mjs --sizes desktop,mobile,laptop,tablet   # laptop 1280x800, tablet 1024x768
node scripts/shots.mjs --no-build               # reuse dist-shots/ (when only re-shooting)
node scripts/shots.mjs --full                   # full scroll height (cap 5000px)
node scripts/shots.mjs --path /my-calendar --name cal-popup --eval "document.querySelector('button').click()"
```
Output: `frontend/shots/<route>-<mode>-<size>.png` (view with the Read tool). It copies `backend/speech2text.db` → `backend/eval/work_ui.db`, runs the backend on :8790 with `S2T_ENABLE_REWRITE=false`, builds the frontend with `VITE_API_BASE_URL` to `dist-shots/` and serves it on :4173, drives headless Edge/Chrome over CDP (:9333; override binary with `CHROME_PATH`), prints page console errors, and stops everything. Routes: home, calendar, manage, qa, transcribe (richest session id from the DB), transcribe-empty, design. Add routes/`steps` (JS strings or ms waits) in `ALL_ROUTES` inside the script. **Run builds with `npm run build` for dist/ and shots with the script — they use different out dirs, so parallel agents do not clash on dist; but only one agent should run the harness at a time (fixed ports).**

## Migration checklist for a page
1. Wrap in `PageShell`; no own nav/background wrappers.
2. Replace legacy tokens (table above), `rounded-sm` square cards → `Card`/`GroupedList`, hand-made buttons → `Button`, tab-like buttons → `SegmentedControl`, modals/popovers → `Modal`/`Popover`, `<i className="ri-…">` → `Icon`, error text → `Banner`/toast.
3. Shoot light+dark, desktop+mobile; look for truncation, contrast, overflow.

## Conventions added in the final review
- **Contrast**: text tokens were tuned to WCAG AA on bg/surface/surface-2/fill (light: `label-2 #55555a`, `label-3 #66666b`; dark: `label-2 #b4b4b9`, `label-3 #a0a0a5`; `*-text` semantic colours darkened). Use `label-3` only for secondary text/placeholders, never for essential information below 4.5:1 on tinted fills you invent yourself.
- **Touch targets**: on phones Button/IconButton `sm`/`md` get an invisible `::after` hit area (>=44px), form controls are 44px high with 16px text (no iOS zoom), SegmentedControl is 44px. Keep new custom buttons >=44px or give them the same trick.
- **Colour is never the only signal**: pair subject dots with names, status colours with icon/text (`Banner`, `Badge dot`).
- **Page structure**: every route has exactly one `h1` (use `PageShell title`; chat-style pages use an `sr-only` h1). Long text wraps (`overflow-wrap: break-word` on headings/paragraphs); use `truncate` + `title` only for single-line list rows.
- **Language**: `<html lang="vi">`; wrap Chinese/English user content in an element with `lang="zh-Hant"` / `lang="en"` when the language is known (transcript text does this).
- **Focus**: Modal and Popover move focus in and restore it; Esc closes; icon-only buttons need `label`.
- **Document viewer zoom** (`components/documents/`): `useZoomPan` + `ZoomableImage` + `ZoomControls`, maths in `utils/zoom.js` (`node scripts/test-zoom.mjs`, e2e `node scripts/zoom-e2e.mjs`, report in `ZOOM_TEST_REPORT.md`). Overlays are positioned in % inside the page box; never transform-scale them. A `Popover` inside a `Modal` now closes alone on Esc (capture phase).
- **Công thức & bảng** (`components/ui/Math.jsx`, `MarkdownTable.jsx`, `RichText.jsx`; pure logic `utils/richText.js` + `utils/mathRender.js`, tests `node scripts/test-richtext.mjs`, real-data ratio `node scripts/render-ratio.mjs`):
  `<Math tex displayMode />` (KaTeX, loaded lazily with its CSS/woff2 fonts only when a formula is on screen; bad LaTeX -> light normalisation -> monospace source + "Không hiển thị được công thức"), `<MathText text>` (inline `$..$`, `$$..$$`, `\(..\)`, `\[..\]`, backtick TeX, **bold**, `code`; prices like "$5" stay text; unterminated `$` stays text while streaming), `<MarkdownTable markdown>` (header, zebra, numeric columns right, `:--:` alignment, sticky header, fade edges, TSV copy), `<RichText text>` (paragraphs / nested lists / tables / display formulas). Do not export `Math` from `ui/index.js` (it would shadow the global); import from the file. Gallery: `/design` section "Công thức & bảng" (dev only).

## SegmentedControl conventions (2026-10-10)
- Segments are equal-width grid columns with a gap (2px; 4px when `stacked`), `min-w-0`, horizontal padding 12px (inline) / 6px (stacked), label in a `truncate whitespace-nowrap` span. Never put a badge inside `label`; use `count` (small pill inside the segment, after the label, or beside the icon when stacked) so the label is not pushed or overlapped.
- 3+ labelled tabs in a narrow panel (<= ~360px, e.g. the session "Thêm tri thức" tabs): use `stacked` with an `icon` per option (icon + count above a short label, min 56px tall; label may wrap to 2 lines as the last resort, use `<wbr />` after "/").
- Focus ring is `:focus-visible` only and drawn inset (`outline-offset: -2px`) so it never hugs neighbours. Hit area `::after` extends vertically only.
- Check with the harness: probe `[role=radiogroup]` buttons - gaps >= 2px (4px stacked), `scrollWidth <= clientWidth`, count inside its button; heights >= 44px on phones.
