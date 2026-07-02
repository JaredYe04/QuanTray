# QuanTray Design System

> Financial cockpit dashboard. taste-skill dials: VARIANCE=5, MOTION=3, DENSITY=8.

## Brand

- **Product**: QuanTray 量化交易平台
- **Tone**: Professional, data-dense, trustworthy
- **Audience**: Quant developers and traders (CN primary)

## Typography

- **Font stack**: `"Inter", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif`
- **Base sizes**: sm=12px, md=14px, lg=16px, xl=18px (via `--font-size-base`)
- **Scale**: h1 1.25rem, h2 1.125rem, h3 1rem, body var(--font-size-base)
- **Density 8**: prefer `text-xs` (12px) for tables, nav, forms; `text-sm` for section titles

## Color tokens

Source of truth: `src/styles/tokens.css`. Applied via `[data-theme]` and preference attrs on `<html>`.

### Surfaces (dark default)

| Token | Dark | Light | Usage |
|-------|------|-------|-------|
| `--bg-primary` | `#0f1419` | `#f8fafc` | App background |
| `--bg-secondary` | `#1a2332` | `#ffffff` | Cards, sidebar |
| `--bg-tertiary` | `#242f3f` | `#f1f5f9` | Inputs, table hover |
| `--bg-hover` | `#2d3a4f` | `#e2e8f0` | Ghost button hover |

### Text

| Token | Purpose |
|-------|---------|
| `--text-primary` | Headings, values |
| `--text-secondary` | Labels, descriptions |
| `--text-muted` | Hints, table headers |

### Semantic

| Token | Purpose |
|-------|---------|
| `--accent` / `--accent-hover` | Primary actions, active nav |
| `--accent-muted` | Active nav background |
| `--color-up` / `--color-down` | Price direction (user-configurable) |
| `--color-up-muted` / `--color-down-muted` | P&L row tints |
| `--success`, `--danger`, `--warning` | Status badges |
| `--border`, `--border-light` | Dividers, card borders |

### Tailwind bridge (`src/index.css` `@theme`)

| CSS var | Tailwind utility |
|---------|------------------|
| `--bg-primary` | `bg-background` |
| `--text-primary` | `text-foreground` |
| `--bg-secondary` | `bg-card` |
| `--accent` | `bg-primary`, `text-primary`, `ring-ring` |
| `--bg-tertiary` | `bg-secondary`, `bg-muted` |
| `--border` | `border-border` |

Charts must read colors from preferences / CSS vars — never hardcode hex in chart components.

## Layout

- **Sidebar**: `220px` (`--sidebar-width`), icon + label nav, shadcn `Button` ghost variant
- **Header**: `48px` (`--header-height`), health status badge
- **Content**: `16px` padding (`p-4`), fluid max-width
- **App shell**: `src/components/layout/AppShell.tsx`
- **Cards**: `--radius-lg` 10px, 1px border `--border`, compact `p-3` padding

## Components (shadcn/ui)

Location: `src/components/ui/`. Merge helper: `cn()` in `src/lib/utils/cn.ts`.

| Component | Variants / notes |
|-----------|------------------|
| `Button` | `default` (accent), `secondary`, `ghost`, `outline`, `destructive`, `link`; sizes `sm`/`default`/`lg`/`icon` |
| `Card` | Header, Title, Description, Content, Footer |
| `Input` | Dense `h-8`, `text-xs` |
| `Label` | `text-xs`, muted |
| `Select` | Radix select, popover surfaces |
| `Tabs` | Compact list + active primary tint |
| `Table` | Dense rows (`py-1.5`), uppercase micro headers |

### Usage patterns

- **Primary action**: `<Button>` default variant
- **Nav links**: `<Button variant="ghost" asChild><NavLink /></Button>`
- **Settings**: `Select` + `Label` (SA-2 owns business logic)
- **Monitoring**: `Tabs` for alerts/audit
- **Market tables**: `Table` primitives (SA market page owns data)

## Motion

- Transitions: **150ms** ease on hover/focus only (`duration-150`)
- No scroll animations or parallax
- MOTION=3: subtle state changes only

## Accessibility

- WCAG AA contrast minimum
- Focus rings: `focus-visible:ring-2 ring-ring`
- Keyboard nav for sidebar links (native `NavLink` + focus styles)
- `aria-label` on sidebar, `aria-live` on health badge

## Charts

- K-line: TradingView Lightweight Charts
- Equity curves: Recharts (secondary)
- Colors from `usePreferences()` — never hardcode hex in chart components

## Tooling

- **Tailwind CSS v4** via `@tailwindcss/vite` + `postcss.config.mjs`
- **Path alias**: `@/` → `src/`
- **Merge**: see `src/integration/app-merge-notes.md`
