export interface UserPreferences {
  schemaVersion: 1;
  locale: "zh-CN" | "en";
  fontSize: "sm" | "md" | "lg" | "xl";
  theme: "light" | "dark" | "system";
  priceColorScheme: "cn" | "us";
}

export const STORAGE_KEY = "quantray-preferences";

export const DEFAULT_PREFERENCES: UserPreferences = {
  schemaVersion: 1,
  locale: "zh-CN",
  fontSize: "lg",
  theme: "dark",
  priceColorScheme: "cn",
};

export function loadPreferences(): UserPreferences {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFERENCES;

    const parsed = JSON.parse(raw) as Partial<UserPreferences>;
    return {
      ...DEFAULT_PREFERENCES,
      ...parsed,
      schemaVersion: 1,
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function savePreferences(preferences: UserPreferences): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
}
