import type { UTCTimestamp } from "lightweight-charts";
import { barChartTime, isDailyInterval } from "@/lib/chartTime";
import type { Trade } from "@/lib/types";

export interface TradeChartMarker {
  time: UTCTimestamp;
  position: "belowBar" | "aboveBar";
  color: string;
  shape: "arrowUp" | "arrowDown";
  text: string;
}

export function tradesToChartMarkers(
  trades: Trade[],
  symbol: string,
  interval: string,
  upColor: string,
  downColor: string,
): TradeChartMarker[] {
  const daily = isDailyInterval(interval);
  const sym = symbol.toUpperCase();
  const grouped = new Map<string, { buy: number; sell: number }>();

  for (const trade of trades) {
    if (trade.symbol.toUpperCase() !== sym) continue;
    const unix = Math.floor(new Date(trade.timestamp).getTime() / 1000);
    const key = daily
      ? `${unixToBusinessDayKey(unix)}`
      : String(Math.floor(unix / 60) * 60);
    const bucket = grouped.get(key) ?? { buy: 0, sell: 0 };
    if (trade.side === "buy") bucket.buy += 1;
    else bucket.sell += 1;
    grouped.set(key, bucket);
  }

  const markers: TradeChartMarker[] = [];
  for (const [key, counts] of grouped) {
    const unix = daily ? businessDayKeyToUnix(key) : Number(key);
    const time = barChartTime(unix, daily) as UTCTimestamp;
    if (counts.buy > 0) {
      markers.push({
        time,
        position: "belowBar",
        color: upColor,
        shape: "arrowUp",
        text: counts.buy > 1 ? `B${counts.buy}` : "B",
      });
    }
    if (counts.sell > 0) {
      markers.push({
        time,
        position: "aboveBar",
        color: downColor,
        shape: "arrowDown",
        text: counts.sell > 1 ? `S${counts.sell}` : "S",
      });
    }
  }

  return markers.sort((a, b) => {
    const ta = typeof a.time === "number" ? a.time : 0;
    const tb = typeof b.time === "number" ? b.time : 0;
    return ta - tb;
  });
}

function unixToBusinessDayKey(unix: number): string {
  const d = new Date(unix * 1000);
  return `${d.getUTCFullYear()}-${d.getUTCMonth() + 1}-${d.getUTCDate()}`;
}

function businessDayKeyToUnix(key: string): number {
  const [y, m, d] = key.split("-").map(Number);
  return Math.floor(Date.UTC(y, m - 1, d) / 1000);
}
