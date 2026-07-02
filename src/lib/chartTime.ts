/** Convert lightweight-charts Time to unix seconds for bar lookup. */
export function chartTimeToUnix(time: unknown): number | null {
  if (typeof time === "number") return time;
  if (time && typeof time === "object" && "year" in time && "month" in time && "day" in time) {
    const t = time as { year: number; month: number; day: number };
    return Math.floor(Date.UTC(t.year, t.month - 1, t.day) / 1000);
  }
  return null;
}

export function unixToBusinessDay(unix: number): { year: number; month: number; day: number } {
  const d = new Date(unix * 1000);
  return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
}

export function isDailyInterval(interval: string): boolean {
  return interval === "1d" || interval === "1wk" || interval === "1mo";
}

export function barChartTime(unix: number, daily: boolean): number | { year: number; month: number; day: number } {
  return daily ? unixToBusinessDay(unix) : unix;
}

export function findBarByTime<T extends { time: number }>(
  bars: T[],
  time: unknown,
): T | undefined {
  const unix = chartTimeToUnix(time);
  if (unix === null) return undefined;

  const exact = bars.find((b) => b.time === unix);
  if (exact) return exact;

  const clickDay = unixToBusinessDay(unix);
  return bars.find((b) => {
    const bd = unixToBusinessDay(b.time);
    return bd.year === clickDay.year && bd.month === clickDay.month && bd.day === clickDay.day;
  });
}
