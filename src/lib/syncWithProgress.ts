import { api } from "@/lib/api";
import type { BarInterval } from "@/lib/types/market";

/** Sync symbol history with granular progress reporting. */
export async function syncSymbolData(
  symbol: string,
  interval: BarInterval = "1d",
  full = false,
  report?: (pct: number) => void,
  start?: string,
  onDetail?: (detail: string) => void,
) {
  onDetail?.("Connecting to data source…");
  report?.(5);
  onDetail?.(`Downloading ${symbol} bars…`);
  report?.(15);
  const result = await api.syncData({ symbol, interval, full, start });
  onDetail?.(`Persisting ${result.bars_synced} bars (${result.source})…`);
  report?.(85);
  report?.(100);
  return result;
}
