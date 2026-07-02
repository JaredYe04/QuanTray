import { useCallback, useMemo, useRef, useState } from "react";
import { BoxSelect, MousePointer2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { CandlestickChart } from "./CandlestickChart";
import { computeRangeStats } from "@/lib/marketUtils";
import { formatCurrency, formatNumber, formatPercent, pnlClass } from "@/lib/utils";
import type { BarInterval, CandlePoint, ChartOhlcv, ChartRangeStats } from "@/lib/types/market";
import type { Trade } from "@/lib/types";
import type { ChartTheme } from "@/lib/chartTheme";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils/cn";

type InteractionMode = "crosshair" | "range";

interface ChartPanelProps {
  data: CandlePoint[];
  interval: BarInterval;
  height?: number;
  theme?: ChartTheme;
  upColor?: string;
  downColor?: string;
  locale?: string;
  onNeedEarlierData?: (earliestTime: number) => void;
  loading?: boolean;
  symbol?: string;
  trades?: Trade[];
}

export function ChartPanel({
  data,
  interval,
  height = 400,
  theme,
  upColor,
  downColor,
  locale = "zh-CN",
  onNeedEarlierData,
  loading,
  symbol = "",
  trades = [],
}: ChartPanelProps) {
  const { t } = useTranslation();
  const [hoverBar, setHoverBar] = useState<ChartOhlcv | null>(null);
  const [rangeStats, setRangeStats] = useState<ChartRangeStats | null>(null);
  const [selectStart, setSelectStart] = useState<number | null>(null);
  const [hoverRangeEnd, setHoverRangeEnd] = useState<number | null>(null);
  const [mode, setMode] = useState<InteractionMode>("crosshair");
  const selectStartRef = useRef<number | null>(null);
  const modeRef = useRef(mode);
  modeRef.current = mode;
  selectStartRef.current = selectStart;

  const display = useMemo(
    () =>
      hoverBar ??
      (data.length
        ? {
            time: data[data.length - 1].time,
            open: data[data.length - 1].open,
            high: data[data.length - 1].high,
            low: data[data.length - 1].low,
            close: data[data.length - 1].close,
            volume: data[data.length - 1].volume ?? 0,
            changePct:
              data.length > 1
                ? (data[data.length - 1].close - data[data.length - 2].close) /
                  data[data.length - 2].close
                : 0,
          }
        : null),
    [hoverBar, data],
  );

  const handleCrosshair = useCallback(
    (bar: ChartOhlcv | null) => {
      if (modeRef.current === "range" && selectStartRef.current !== null) {
        setHoverRangeEnd(bar?.time ?? null);
        return;
      }
      if (modeRef.current === "crosshair") {
        setHoverBar(bar);
      }
    },
    [],
  );

  const handleBarClick = useCallback(
    (bar: ChartOhlcv) => {
      if (modeRef.current !== "range") return;
      const start = selectStartRef.current;
      if (start === null) {
        setSelectStart(bar.time);
        setHoverRangeEnd(bar.time);
        setRangeStats(null);
        return;
      }
      const lo = Math.min(start, bar.time);
      const hi = Math.max(start, bar.time);
      setRangeStats(computeRangeStats(data, lo, hi));
      setSelectStart(null);
      setHoverRangeEnd(null);
    },
    [data],
  );

  const clearRange = () => {
    setSelectStart(null);
    setHoverRangeEnd(null);
    setRangeStats(null);
  };

  const switchMode = (next: InteractionMode) => {
    setMode(next);
    setSelectStart(null);
    setHoverRangeEnd(null);
    setRangeStats(null);
  };

  const rangeHighlight = useMemo(() => {
    if (rangeStats) {
      return { from: rangeStats.startTime, to: rangeStats.endTime };
    }
    if (selectStart !== null && hoverRangeEnd !== null) {
      return { from: selectStart, to: hoverRangeEnd };
    }
    return null;
  }, [rangeStats, selectStart, hoverRangeEnd]);

  const intradayNote = interval === "1m" || interval === "5m";

  return (
    <div className="flex flex-col gap-3">
      {display && (
        <div className="grid grid-cols-2 gap-2 rounded-lg border border-border bg-secondary/40 p-3 sm:grid-cols-6">
          <Stat label={t("chart.open")} value={formatCurrency(display.open, 2, locale)} />
          <Stat label={t("chart.high")} value={formatCurrency(display.high, 2, locale)} />
          <Stat label={t("chart.low")} value={formatCurrency(display.low, 2, locale)} />
          <Stat
            label={t("chart.close")}
            value={formatCurrency(display.close, 2, locale)}
            className={pnlClass(display.changePct)}
          />
          <Stat label={t("chart.volume")} value={formatNumber(display.volume, 0, locale)} />
          <Stat
            label={t("chart.change")}
            value={formatPercent(display.changePct)}
            className={pnlClass(display.changePct)}
          />
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <div className="flex rounded-lg border border-border p-0.5">
          <Button
            size="sm"
            variant={mode === "crosshair" ? "default" : "ghost"}
            className="h-8 gap-1.5 px-3"
            onClick={() => switchMode("crosshair")}
            title={t("chart.modeCrosshair")}
          >
            <MousePointer2 className="size-3.5" />
            {t("chart.modeCrosshair")}
          </Button>
          <Button
            size="sm"
            variant={mode === "range" ? "default" : "ghost"}
            className="h-8 gap-1.5 px-3"
            onClick={() => switchMode("range")}
            title={t("chart.modeRange")}
          >
            <BoxSelect className="size-3.5" />
            {t("chart.modeRange")}
          </Button>
        </div>
        {mode === "range" && selectStart !== null && (
          <span className="text-xs text-muted-foreground">{t("chart.selectEndHint")}</span>
        )}
        {rangeStats && (
          <Button size="sm" variant="ghost" onClick={clearRange}>
            {t("chart.clearRange")}
          </Button>
        )}
      </div>

      {rangeStats && (
        <div className="rounded-lg border border-primary/30 bg-primary/5 p-3 text-sm">
          <div className="mb-1 font-medium">{t("chart.rangeStats")}</div>
          <div className="flex flex-wrap gap-4 text-muted-foreground">
            <span>
              {t("chart.bars")}: {rangeStats.barCount}
            </span>
            <span>
              {t("chart.high")}: {formatCurrency(rangeStats.high, 2, locale)}
            </span>
            <span>
              {t("chart.low")}: {formatCurrency(rangeStats.low, 2, locale)}
            </span>
            <span className={pnlClass(rangeStats.changePct)}>
              {t("chart.change")}: {formatPercent(rangeStats.changePct)}
            </span>
            <span>
              {t("chart.volume")}: {formatNumber(rangeStats.volume, 0, locale)}
            </span>
          </div>
        </div>
      )}

      {intradayNote && (
        <p className="text-xs text-muted-foreground">{t("chart.intradayLimit")}</p>
      )}

      <div className="relative">
        {loading && data.length > 0 && (
          <div className="absolute right-2 top-2 z-10 rounded-md bg-background/80 px-2 py-1 text-xs text-muted-foreground backdrop-blur">
            {t("chart.loadingMore")}
          </div>
        )}
        {data.length === 0 && loading ? (
          <div className="flex h-[400px] items-center justify-center text-muted-foreground">
            {t("common.loading")}
          </div>
        ) : data.length === 0 ? (
          <div className="flex h-[400px] items-center justify-center text-muted-foreground">
            {t("market.noData")}
          </div>
        ) : (
          <CandlestickChart
            data={data}
            height={height}
            theme={theme}
            upColor={upColor}
            downColor={downColor}
            fitContentOnUpdate={false}
            cursorClassName={mode === "range" ? "cursor-crosshair" : "cursor-default"}
            onCrosshairMove={handleCrosshair}
            onBarClick={handleBarClick}
            onNeedEarlierData={onNeedEarlierData}
            interval={interval}
            symbol={symbol}
            rangeHighlight={rangeHighlight}
            trades={trades}
          />
        )}
      </div>

      <p className="text-xs text-muted-foreground">
        {mode === "range" ? t("chart.rangeSelectHint") : t("chart.crosshairHint")}
      </p>
    </div>
  );
}

function Stat({
  label,
  value,
  className,
}: {
  label: string;
  value: string;
  className?: string;
}) {
  return (
    <div>
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className={cn("text-sm font-semibold tabular-nums", className)}>{value}</div>
    </div>
  );
}
