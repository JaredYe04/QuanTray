import { useCallback, useEffect, useRef } from "react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type MouseEventParams,
  type UTCTimestamp,
} from "lightweight-charts";
import { getChartColors, type ChartTheme } from "@/lib/chartTheme";
import { barChartTime, chartTimeToUnix, findBarByTime, isDailyInterval } from "@/lib/chartTime";
import { dedupeTimeSeries } from "@/lib/marketUtils";
import type { CandlePoint, ChartOhlcv } from "@/lib/types/market";
import type { Trade } from "@/lib/types";
import { tradesToChartMarkers } from "@/lib/tradeMarkers";
import { cn } from "@/lib/utils/cn";

export interface RangeHighlight {
  from: number;
  to: number;
}

export interface CandlestickChartProps {
  data: CandlePoint[];
  height?: number;
  upColor?: string;
  downColor?: string;
  theme?: ChartTheme;
  fitContentOnUpdate?: boolean;
  cursorClassName?: string;
  onCrosshairMove?: (bar: ChartOhlcv | null) => void;
  onBarClick?: (bar: ChartOhlcv) => void;
  onNeedEarlierData?: (earliestTime: number) => void;
  interval?: string;
  symbol?: string;
  rangeHighlight?: RangeHighlight | null;
  trades?: Trade[];
}

export function CandlestickChart({
  data,
  height = 360,
  upColor,
  downColor,
  theme,
  fitContentOnUpdate = true,
  cursorClassName,
  onCrosshairMove,
  onBarClick,
  onNeedEarlierData,
  interval = "1d",
  symbol = "",
  rangeHighlight = null,
  trades = [],
}: CandlestickChartProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const highlightRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volumeRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const dataRef = useRef(data);
  const rangeHighlightRef = useRef(rangeHighlight);
  const onCrosshairRef = useRef(onCrosshairMove);
  const onBarClickRef = useRef(onBarClick);
  const onNeedEarlierRef = useRef(onNeedEarlierData);
  const lastEarlierRequestRef = useRef<string | null>(null);
  const hasFitRef = useRef(false);
  const dailyBars = isDailyInterval(interval);
  dataRef.current = data;
  rangeHighlightRef.current = rangeHighlight;
  onCrosshairRef.current = onCrosshairMove;
  onBarClickRef.current = onBarClick;
  onNeedEarlierRef.current = onNeedEarlierData;

  const updateRangeHighlight = useCallback(() => {
    const chart = chartRef.current;
    const el = highlightRef.current;
    const highlight = rangeHighlightRef.current;
    if (!chart || !el) return;

    if (!highlight) {
      el.style.display = "none";
      return;
    }

    const lo = Math.min(highlight.from, highlight.to);
    const hi = Math.max(highlight.from, highlight.to);
    const fromCoord = chart.timeScale().timeToCoordinate(barChartTime(lo, dailyBars) as never);
    const toCoord = chart.timeScale().timeToCoordinate(barChartTime(hi, dailyBars) as never);

    if (fromCoord == null || toCoord == null) {
      el.style.display = "none";
      return;
    }

    const left = Math.min(fromCoord, toCoord);
    const width = Math.max(Math.abs(toCoord - fromCoord), 3);
    el.style.display = "block";
    el.style.left = `${left}px`;
    el.style.width = `${width}px`;
  }, [dailyBars]);

  useEffect(() => {
    hasFitRef.current = false;
    lastEarlierRequestRef.current = null;
  }, [symbol, interval]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const colors = getChartColors(theme);
    const up = upColor ?? colors.up;
    const down = downColor ?? colors.down;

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
      crosshair: { mode: 1 },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: up,
      downColor: down,
      borderUpColor: up,
      borderDownColor: down,
      wickUpColor: up,
      wickDownColor: down,
    });

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "",
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.8, bottom: 0 },
    });

    chartRef.current = chart;
    candleRef.current = candleSeries;
    volumeRef.current = volumeSeries;

    const barFromTime = (time: unknown): ChartOhlcv | null => {
      const bar = findBarByTime(dataRef.current, time);
      if (!bar) return null;
      const unix = chartTimeToUnix(time) ?? bar.time;
      const prev = dataRef.current.filter((b) => b.time < unix).pop();
      const changePct = prev ? (bar.close - prev.close) / prev.close : 0;
      return {
        time: bar.time,
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
        volume: bar.volume ?? 0,
        changePct,
      };
    };

    const onCrosshair = (param: MouseEventParams) => {
      if (!onCrosshairRef.current) return;
      if (!param.time) {
        onCrosshairRef.current(null);
        return;
      }
      const bar = barFromTime(param.time as number);
      onCrosshairRef.current(bar);
    };

    const onClick = (param: MouseEventParams) => {
      if (!onBarClickRef.current || !param.time) return;
      const bar = barFromTime(param.time as number);
      if (bar) onBarClickRef.current(bar);
    };

    const onVisibleRange = () => {
      updateRangeHighlight();
      const cb = onNeedEarlierRef.current;
      const points = dataRef.current;
      if (!cb || points.length === 0) return;

      const visible = chart.timeScale().getVisibleRange();
      if (!visible) return;

      const earliestTime = points[0].time as number;
      const visibleFrom = chartTimeToUnix(visible.from);
      if (visibleFrom === null || visibleFrom >= earliestTime - 86400) return;

      const requestKey = `${earliestTime}`;
      if (lastEarlierRequestRef.current === requestKey) return;
      lastEarlierRequestRef.current = requestKey;
      cb(earliestTime);
    };

    chart.subscribeCrosshairMove(onCrosshair);
    chart.subscribeClick(onClick);
    chart.timeScale().subscribeVisibleLogicalRangeChange(onVisibleRange);

    const observer = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth });
      updateRangeHighlight();
    });
    observer.observe(container);

    return () => {
      chart.unsubscribeCrosshairMove(onCrosshair);
      chart.unsubscribeClick(onClick);
      chart.timeScale().unsubscribeVisibleLogicalRangeChange(onVisibleRange);
      observer.disconnect();
      chart.remove();
      chartRef.current = null;
      candleRef.current = null;
      volumeRef.current = null;
    };
  }, [height, theme, upColor, downColor, updateRangeHighlight]);

  useEffect(() => {
    const candleSeries = candleRef.current;
    const volumeSeries = volumeRef.current;
    if (!candleSeries || !volumeSeries) return;

    const colors = getChartColors(theme);
    const sorted = dedupeTimeSeries(data).filter(
      (bar) =>
        Number.isFinite(bar.open) &&
        Number.isFinite(bar.high) &&
        Number.isFinite(bar.low) &&
        Number.isFinite(bar.close),
    );

    try {
      candleSeries.setData(
        sorted.map((bar) => ({
          time: barChartTime(bar.time, dailyBars) as UTCTimestamp,
          open: bar.open,
          high: bar.high,
          low: bar.low,
          close: bar.close,
        })),
      );

      volumeSeries.setData(
        sorted.map((bar) => ({
          time: barChartTime(bar.time, dailyBars) as UTCTimestamp,
          value: bar.volume ?? 0,
          color: bar.close >= bar.open ? colors.upMuted : colors.downMuted,
        })),
      );
    } catch {
      return;
    }

    if (fitContentOnUpdate && !hasFitRef.current && sorted.length > 0) {
      chartRef.current?.timeScale().fitContent();
      hasFitRef.current = true;
    }
    updateRangeHighlight();
  }, [data, theme, upColor, downColor, fitContentOnUpdate, dailyBars, updateRangeHighlight]);

  useEffect(() => {
    const candleSeries = candleRef.current;
    if (!candleSeries || !("setMarkers" in candleSeries)) return;
    const colors = getChartColors(theme);
    const up = upColor ?? colors.up;
    const down = downColor ?? colors.down;
    const markers = tradesToChartMarkers(trades, symbol, interval, up, down);
    (
      candleSeries as ISeriesApi<"Candlestick"> & {
        setMarkers: (m: ReturnType<typeof tradesToChartMarkers>) => void;
      }
    ).setMarkers(markers);
  }, [trades, symbol, interval, theme, upColor, downColor]);

  useEffect(() => {
    updateRangeHighlight();
  }, [rangeHighlight, updateRangeHighlight]);

  return (
    <div ref={wrapRef} className={cn("relative w-full", cursorClassName)}>
      <div ref={containerRef} className="w-full" />
      <div
        ref={highlightRef}
        className="pointer-events-none absolute top-0 z-[5] rounded-sm border border-primary/60 bg-primary/20 shadow-[inset_0_0_0_1px_rgba(var(--primary),0.15)]"
        style={{ height: `${height}px`, display: "none" }}
      />
    </div>
  );
}
