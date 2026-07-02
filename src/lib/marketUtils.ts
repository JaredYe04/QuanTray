export function instrumentDisplayName(
  instrument: { name_en?: string; name_zh?: string; name?: string; symbol: string },
  locale: string,
): string {
  if (locale === "zh-CN" && instrument.name_zh) return instrument.name_zh;
  return instrument.name_en || instrument.name || instrument.symbol;
}

/** lightweight-charts requires strictly ascending unique timestamps. */
export function dedupeTimeSeries<T extends { time: number }>(points: T[]): T[] {
  if (points.length <= 1) return points;
  const sorted = [...points].sort((a, b) => a.time - b.time);
  const out: T[] = [];
  for (const p of sorted) {
    const last = out[out.length - 1];
    if (last && last.time === p.time) out[out.length - 1] = p;
    else out.push(p);
  }
  return out;
}

export function computeRangeStats(
  bars: Array<{ time: number; open: number; high: number; low: number; close: number; volume?: number }>,
  startTime: number,
  endTime: number,
) {
  const slice = bars.filter((b) => b.time >= startTime && b.time <= endTime);
  if (slice.length === 0) return null;
  const open = slice[0].open;
  const close = slice[slice.length - 1].close;
  const high = Math.max(...slice.map((b) => b.high));
  const low = Math.min(...slice.map((b) => b.low));
  const volume = slice.reduce((sum, b) => sum + (b.volume ?? 0), 0);
  const changePct = open ? (close - open) / open : 0;
  return {
    startTime,
    endTime,
    open,
    high,
    low,
    close,
    volume,
    changePct,
    barCount: slice.length,
  };
}
