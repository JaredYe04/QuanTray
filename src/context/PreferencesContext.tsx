import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import i18n from "../lib/i18n";
import {
  DEFAULT_PREFERENCES,
  loadPreferences,
  savePreferences,
  type UserPreferences,
} from "../lib/preferences";

const FONT_SIZE_MAP: Record<UserPreferences["fontSize"], string> = {
  sm: "16px",
  md: "18px",
  lg: "21px",
  xl: "23px",
};

const PRICE_COLORS: Record<
  UserPreferences["priceColorScheme"],
  { up: string; down: string; upMuted: string; downMuted: string }
> = {
  cn: {
    up: "#ef4444",
    down: "#22c55e",
    upMuted: "rgba(239, 68, 68, 0.15)",
    downMuted: "rgba(34, 197, 94, 0.15)",
  },
  us: {
    up: "#22c55e",
    down: "#ef4444",
    upMuted: "rgba(34, 197, 94, 0.15)",
    downMuted: "rgba(239, 68, 68, 0.15)",
  },
};

function resolveTheme(theme: UserPreferences["theme"]): "light" | "dark" {
  if (theme === "system") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  return theme;
}

function applyPreferences(preferences: UserPreferences): void {
  const root = document.documentElement;
  const resolvedTheme = resolveTheme(preferences.theme);
  const colors = PRICE_COLORS[preferences.priceColorScheme];

  root.setAttribute("data-theme", resolvedTheme);
  root.setAttribute("data-font-size", preferences.fontSize);
  root.setAttribute("data-price-scheme", preferences.priceColorScheme);
  root.setAttribute("lang", preferences.locale);
  root.style.setProperty("--font-size-base", FONT_SIZE_MAP[preferences.fontSize]);
  root.style.setProperty("--color-up", colors.up);
  root.style.setProperty("--color-down", colors.down);
  root.style.setProperty("--color-up-muted", colors.upMuted);
  root.style.setProperty("--color-down-muted", colors.downMuted);
}

interface PreferencesContextValue {
  preferences: UserPreferences;
  updatePreferences: (patch: Partial<UserPreferences>) => void;
  setPreferences: (preferences: UserPreferences) => void;
}

const PreferencesContext = createContext<PreferencesContextValue | null>(null);

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferencesState] = useState<UserPreferences>(() =>
    loadPreferences(),
  );

  const persist = useCallback((next: UserPreferences) => {
    setPreferencesState(next);
    savePreferences(next);
    applyPreferences(next);
    void i18n.changeLanguage(next.locale);
  }, []);

  const updatePreferences = useCallback((patch: Partial<UserPreferences>) => {
    setPreferencesState((prev) => {
      const next = { ...prev, ...patch, schemaVersion: 1 as const };
      savePreferences(next);
      applyPreferences(next);
      void i18n.changeLanguage(next.locale);
      return next;
    });
  }, []);

  const setPreferences = useCallback(
    (next: UserPreferences) => {
      persist({ ...DEFAULT_PREFERENCES, ...next, schemaVersion: 1 });
    },
    [persist],
  );

  useEffect(() => {
    applyPreferences(preferences);
    void i18n.changeLanguage(preferences.locale);
  }, [preferences]);

  useEffect(() => {
    if (preferences.theme !== "system") return;

    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => applyPreferences(preferences);

    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [preferences]);

  const value = useMemo(
    () => ({ preferences, updatePreferences, setPreferences }),
    [preferences, updatePreferences, setPreferences],
  );

  return (
    <PreferencesContext.Provider value={value}>
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences(): PreferencesContextValue {
  const context = useContext(PreferencesContext);
  if (!context) {
    throw new Error("usePreferences must be used within PreferencesProvider");
  }
  return context;
}
