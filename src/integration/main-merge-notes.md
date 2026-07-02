# main.tsx merge notes (SA-2 i18n + Preferences)

The main agent should wire i18n initialization and `PreferencesProvider` in `src/main.tsx`. Do **not** modify routing in `App.tsx`.

## 1. Add imports

```tsx
import "./styles/tokens.css";
import "./lib/i18n";
import { PreferencesProvider } from "./context/PreferencesContext";
```

- `./lib/i18n` — side-effect import; initializes i18next (default `zh-CN`, fallback `en`).
- `./styles/tokens.css` — light/dark surface tokens via `[data-theme="light|dark"]`.
- `PreferencesProvider` — loads `quantray-preferences` from localStorage and applies locale, theme, font size, and price colors to `<html>`.

## 2. Wrap the app tree

Wrap `<App />` inside `PreferencesProvider`, **inside** `QueryClientProvider`:

```tsx
createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <PreferencesProvider>
        <App />
      </PreferencesProvider>
    </QueryClientProvider>
  </StrictMode>,
);
```

## 3. Expected result after merge

| Concern | Applied by |
|---------|------------|
| Locale (`zh-CN` / `en`) | `PreferencesProvider` → `i18n.changeLanguage` |
| Theme (`light` / `dark` / `system`) | `document.documentElement[data-theme]` |
| Font size (`sm`–`xl`) | `--font-size-base` on `<html>` |
| Price colors (`cn` / `us`) | `--color-up`, `--color-down`, muted variants on `<html>` |
| Surface tokens | `tokens.css` selectors `[data-theme="light"]` / `[data-theme="dark"]` |

## 4. Dependencies

Run after merge:

```bash
pnpm install
```

Adds `i18next` and `react-i18next` (already listed in `package.json`).

## 5. Components that require the provider

These throw if rendered outside `PreferencesProvider`:

- `src/pages/Settings.tsx` — Appearance card (`usePreferences`)

These work without the provider but need `./lib/i18n` imported once at startup:

- `src/components/Sidebar.tsx`
- `src/components/Header.tsx`

## 6. Optional follow-up (not in SA-2 scope)

- Import `tokens.css` before `App.css` in `App.tsx` if surface colors should fully override `:root` defaults.
- Pass `preferences.locale` from `usePreferences()` into `formatCurrency` / `formatNumber` / `formatDateTime` / `formatDate` at call sites.
