import type { UserPreferences } from "./preferences";

export type ChartTheme = "light" | "dark";

export interface ChartColors {
  up: string;
  down: string;
  upMuted: string;
  downMuted: string;
  background: string;
  text: string;
  textMuted: string;
  border: string;
  grid: string;
  accent: string;
}

function readCssVar(name: string, fallback: string): string {
  if (typeof document === "undefined") return fallback;
  const value = getComputedStyle(document.documentElement)
    .getPropertyValue(name)
    .trim();
  return value || fallback;
}

export function resolveChartTheme(
  theme: UserPreferences["theme"],
): ChartTheme {
  if (theme === "system") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  return theme;
}

export function getChartColors(theme?: ChartTheme): ChartColors {
  const isDark =
    theme === "dark" ||
    (theme === undefined &&
      document.documentElement.getAttribute("data-theme") !== "light");

  return {
    up: readCssVar("--color-up", "#ef4444"),
    down: readCssVar("--color-down", "#22c55e"),
    upMuted: readCssVar("--color-up-muted", "rgba(239, 68, 68, 0.5)"),
    downMuted: readCssVar("--color-down-muted", "rgba(34, 197, 94, 0.5)"),
    background: readCssVar(
      "--bg-secondary",
      isDark ? "#1a2332" : "#ffffff",
    ),
    text: readCssVar("--text-primary", isDark ? "#e2e8f0" : "#0f172a"),
    textMuted: readCssVar("--text-muted", "#64748b"),
    border: readCssVar("--border", "#2d3a4f"),
    grid: readCssVar("--border", "#2d3a4f"),
    accent: readCssVar("--accent", "#3b82f6"),
  };
}
