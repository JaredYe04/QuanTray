# App.tsx merge notes (SA-4 → main agent)

SA-4 adds Tailwind v4, shadcn/ui primitives, and `AppShell`. **Do not merge blindly** — follow these steps when integrating with SA-2 (i18n/preferences) and the current `App.tsx`.

## 1. CSS entry (required)

Ensure global styles load **once**. Pick one path:

### Option A — `main.tsx` (recommended)

```tsx
import "./index.css";
// remove App.css import from App.tsx if present
```

### Option B — keep `App.css` as bridge (no `main.tsx` edit)

`App.css` already starts with `@import "./index.css";`. Leave `import "./App.css"` in `App.tsx`.

`index.css` imports `src/styles/tokens.css` and Tailwind. Legacy page rules remain in `App.css`.

## 2. Wrap routes with `AppShell`

Replace the inline layout in `App.tsx`:

```tsx
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
// ... page imports

export default function App() {
  return (
    <BrowserRouter>
      <AppShell>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/market" element={<Market />} />
          {/* ... other routes unchanged ... */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
```

Remove direct imports of `Sidebar` and `Header` from `App.tsx` — `AppShell` owns them.

Remove obsolete layout classes if unused elsewhere:

- `.app-layout`
- `.main-content`
- `.content-area`

(Page-level `.card`, `.metric-grid`, etc. in `App.css` stay until pages migrate to shadcn.)

## 3. Preferences / theme (SA-2)

SA-2 should set on `<html>`:

- `data-theme="dark" | "light"`
- `data-font-size="sm" | "md" | "lg" | "xl"`
- `data-price-scheme="cn" | "us"`

Tokens live in `src/styles/tokens.css`. Do not rename CSS variables listed in `docs/INTEGRATION.md`.

## 4. Path alias

`@/*` → `src/*` is configured in `vite.config.ts` and `tsconfig.json`. Use `@/components/ui/button` in new code.

## 5. Sidebar i18n (SA-2)

`Sidebar.tsx` uses placeholder English labels. When SA-2 lands, replace `navItems[].label` with `t("nav.dashboard")` etc. **Do not change route paths.**

## 6. Verify after merge

```bash
pnpm dev:web
pnpm build
```

Check: sidebar nav, header health badge, dark surfaces, dense spacing, focus rings on nav links.

## Files owned by SA-4

| Path | Purpose |
|------|---------|
| `src/index.css` | Tailwind + `@theme` bridge |
| `src/styles/tokens.css` | Design tokens |
| `tailwind.config.ts`, `postcss.config.mjs` | Tailwind v4 |
| `src/components/ui/*` | shadcn primitives |
| `src/lib/utils/cn.ts` | `cn()` helper |
| `src/components/layout/AppShell.tsx` | App chrome |
| `src/components/Sidebar.tsx`, `Header.tsx` | Refactored chrome |
