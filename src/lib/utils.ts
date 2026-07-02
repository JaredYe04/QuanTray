function resolveIntlLocale(locale?: string): string {
  if (locale === "zh-CN") return "zh-CN";
  if (locale === "en") return "en-US";
  return locale ?? "en-US";
}

export function formatCurrency(
  value: number,
  decimals = 2,
  locale?: string,
): string {
  return new Intl.NumberFormat(resolveIntlLocale(locale), {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatNumber(
  value: number,
  decimals = 2,
  locale?: string,
): string {
  return new Intl.NumberFormat(resolveIntlLocale(locale), {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatPercent(value: number, decimals = 2): string {
  return `${(value * 100).toFixed(decimals)}%`;
}

export function formatDateTime(iso: string, locale?: string): string {
  return new Date(iso).toLocaleString(resolveIntlLocale(locale));
}

export function formatDate(iso: string, locale?: string): string {
  return new Date(iso).toLocaleDateString(resolveIntlLocale(locale));
}

export function pnlClass(value: number): string {
  if (value > 0) return "text-[var(--color-up)]";
  if (value < 0) return "text-[var(--color-down)]";
  return "text-muted-foreground";
}

export function toIsoDate(date: Date): string {
  return date.toISOString();
}

export function daysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString();
}
