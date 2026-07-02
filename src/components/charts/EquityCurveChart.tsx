import { useEffect, useMemo, useRef, useState } from "react";
import {
  ColorType,
  createChart,
  LineSeries,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { useTranslation } from "react-i18next";
import { getChartColors, type ChartTheme } from "@/lib/chartTheme";
import { dedupeTimeSeries } from "@/lib/marketUtils";
import { formatCurrency, formatPercent, pnlClass } from "@/lib/utils";
import type { EquitySnapshot } from "@/lib/types/market";
import type { Trade } from "@/lib/types";
import { Button } from "@/components/ui/button";

type RangePreset = "1M" | "3M" | "6M" | "1Y" | "ALL";

interface EquityCurveChartProps {
  data: EquitySnapshot[];
  trades?: Trade[];
  height?: number;
  theme?: ChartTheme;
  locale?: string;
}

function presetStart(preset: RangePreset): Date {
  const now = new Date();
  switch (preset) {
    case "1M":
      return new Date(now.getFullYear(), now.getMonth() - 1, now.getDate());
    case "3M":
      return new Date(now.getFullYear(), now.getMonth() - 3, now.getDate());
    case "6M":
      return new Date(now.getFullYear(), now.getMonth() - 6, now.getDate());
    case "1Y":
      return new Date(now.getFullYear() - 1, now.getMonth(), now.getDate());
    default:
      return new Date(2000, 0, 1);
  }
}

export function EquityCurveChart({
  data,
  trades = [],
  height = 320,
  theme,
  locale = "zh-CN",
}: EquityCurveChartProps) {
  const { t } = useTranslation();
  const containerRef = useRef<HTMLDivElement>(null);
  const seriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const [preset, setPreset] = useState<RangePreset>("3M");
  const [rangeStart, setRangeStart] = useState<number | null>(null);
  const [rangeEnd, setRangeEnd] = useState<number | null>(null);

  const filtered = useMemo(() => {
    const start = presetStart(preset);
    return data.filter((d) => new Date(d.timestamp) >= start);
  }, [data, preset]);

  const chartPoints = useMemo(
    () =>
      dedupeTimeSeries(
        filtered.map((d) => ({
          time: Math.floor(new Date(d.timestamp).getTime() / 1000) as UTCTimestamp,
          value: d.total_asset,
        })),
      ),
    [filtered],
  );

  const markers: Array<{
    time: UTCTimestamp;
    position: "belowBar" | "aboveBar";
    color: string;
    shape: "arrowUp" | "arrowDown";
    text: string;
  }> = useMemo(
    () =>
      trades.map((trade) => ({
        time: Math.floor(new Date(trade.timestamp).getTime() / 1000) as UTCTimestamp,
        position: trade.side === "buy" ? ("belowBar" as const) : ("aboveBar" as const),
        color: trade.side === "buy" ? "var(--color-up)" : "var(--color-down)",
        shape: trade.side === "buy" ? ("arrowUp" as const) : ("arrowDown" as const),
        text: trade.side === "buy" ? "B" : "S",
      })),
    [trades],
  );

  const rangeStats = useMemo(() => {
    if (rangeStart === null || rangeEnd === null || chartPoints.length === 0) return null;
    const start = Math.min(rangeStart, rangeEnd);
    const end = Math.max(rangeStart, rangeEnd);
    const slice = chartPoints.filter((p) => p.time >= start && p.time <= end);
    if (slice.length < 2) return null;
    const open = slice[0].value;
    const close = slice[slice.length - 1].value;
    const high = Math.max(...slice.map((p) => p.value));
    const low = Math.min(...slice.map((p) => p.value));
    const changePct = open ? (close - open) / open : 0;
    const tradeCount = trades.filter((tr) => {
      const ts = Math.floor(new Date(tr.timestamp).getTime() / 1000);
      return ts >= start && ts <= end;
    }).length;
    return { open, close, high, low, changePct, tradeCount, barCount: slice.length };
  }, [rangeStart, rangeEnd, chartPoints, trades]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const colors = getChartColors(theme);
    const chart = createChart(container, {
      width: container.clientWidth,
      height,
      layout: {
        background: { type: ColorType.Solid, color: colors.background },
        textColor: colors.text,
      },
      grid: {
        vertLines: { color: colors.grid },
        horzLines: { color: colors.grid },
      },
      rightPriceScale: { borderColor: colors.border },
      timeScale: { borderColor: colors.border },
    });

    const lineSeries = chart.addSeries(LineSeries, {
      color: colors.accent,
      lineWidth: 2,
    });
    seriesRef.current = lineSeries;

    const observer = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth });
    });
    observer.observe(container);

    return () => {
      observer.disconnect();
      chart.remove();
      seriesRef.current = null;
    };
  }, [height, theme]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    series.setData(chartPoints);
    if (markers.length > 0 && "setMarkers" in series) {
      (series as ISeriesApi<"Line"> & { setMarkers: (m: typeof markers) => void }).setMarkers(
        markers,
      );
    }
    if (chartPoints.length > 0) {
      series.priceScale().applyOptions({ autoScale: true });
    }
  }, [chartPoints, markers]);

  const presets: RangePreset[] = ["1M", "3M", "6M", "1Y", "ALL"];

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-2">
        {presets.map((p) => (
          <Button
            key={p}
            size="sm"
            variant={preset === p ? "default" : "outline"}
            onClick={() => setPreset(p)}
          >
            {p}
          </Button>
        ))}
        <Button
          size="sm"
          variant="outline"
          onClick={() => {
            if (chartPoints.length > 0) {
              setRangeStart(chartPoints[0].time);
              setRangeEnd(chartPoints[chartPoints.length - 1].time);
            }
          }}
        >
          {t("chart.analyzeRange")}
        </Button>
      </div>

      {rangeStats && (
        <div className="rounded-lg border border-border bg-secondary/40 p-3 text-sm">
          <div className="font-medium">{t("chart.equityRange")}</div>
          <div className="mt-1 flex flex-wrap gap-4">
            <span>{t("chart.start")}: {formatCurrency(rangeStats.open, 0, locale)}</span>
            <span>{t("chart.end")}: {formatCurrency(rangeStats.close, 0, locale)}</span>
            <span className={pnlClass(rangeStats.changePct)}>
              {t("chart.pnl")}: {formatCurrency(rangeStats.close - rangeStats.open, 2, locale)} (
              {formatPercent(rangeStats.changePct)})
            </span>
            <span>{t("chart.trades")}: {rangeStats.tradeCount}</span>
          </div>
        </div>
      )}

      <div ref={containerRef} className="w-full" />
    </div>
  );
}
