import { useEffect, useRef } from "react";
import {
  ColorType,
  LineSeries,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { getChartColors, type ChartTheme } from "@/lib/chartTheme";
import { dedupeTimeSeries } from "@/lib/marketUtils";
import type { CandlePoint } from "@/lib/types/market";

export interface IntradayChartProps {
  data: CandlePoint[];
  height?: number;
  upColor?: string;
  downColor?: string;
  theme?: ChartTheme;
}

export function IntradayChart({
  data,
  height = 360,
  upColor,
  downColor,
  theme,
}: IntradayChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const lineRef = useRef<ISeriesApi<"Line"> | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const colors = getChartColors(theme);
    const lineColor = upColor ?? colors.accent;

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
      timeScale: {
        borderColor: colors.border,
        timeVisible: true,
        secondsVisible: false,
      },
    });

    const lineSeries = chart.addSeries(LineSeries, {
      color: lineColor,
      lineWidth: 2,
      crosshairMarkerVisible: true,
    });

    chartRef.current = chart;
    lineRef.current = lineSeries;

    const observer = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth });
    });
    observer.observe(container);

    return () => {
      observer.disconnect();
      chart.remove();
      chartRef.current = null;
      lineRef.current = null;
    };
  }, [height, theme, upColor, downColor]);

  useEffect(() => {
    const lineSeries = lineRef.current;
    if (!lineSeries) return;

    const colors = getChartColors(theme);
    lineSeries.applyOptions({ color: upColor ?? colors.accent });

    const sorted = dedupeTimeSeries(data);

    lineSeries.setData(
      sorted.map((bar) => ({
        time: bar.time as UTCTimestamp,
        value: bar.close,
      })),
    );

    chartRef.current?.timeScale().fitContent();
  }, [data, theme, upColor, downColor]);

  return <div ref={containerRef} className="w-full" />;
}
