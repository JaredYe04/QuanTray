import { useCallback, useMemo, useRef, useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Minus, Plus, ShoppingCart, TrendingDown, TrendingUp } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { getChartColors, resolveChartTheme } from "@/lib/chartTheme";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { prioritizeInstruments } from "@/lib/instrumentOrder";
import { syncSymbolData } from "@/lib/syncWithProgress";
import { formatCurrency, formatPercent, pnlClass } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { useSyncProgress } from "@/context/SyncProgressContext";
import { ChartPanel } from "@/components/charts/ChartPanel";
import { SortableSymbolList } from "@/components/instruments/SortableSymbolList";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { Button } from "@/components/ui/button";
import type { BarInterval, CandlePoint, Instrument } from "@/lib/types/market";
import type { Trade } from "@/lib/types";
import { cn } from "@/lib/utils/cn";
import { daysAgo } from "@/lib/utils";

function barsToChartData(
  bars: Array<{
    timestamp: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>,
): CandlePoint[] {
  return bars.map((bar) => ({
    time: Math.floor(new Date(bar.timestamp).getTime() / 1000),
    open: bar.open,
    high: bar.high,
    low: bar.low,
    close: bar.close,
    volume: bar.volume,
  }));
}

interface FeaturedSpotlightProps {
  instruments: Instrument[];
  activeSymbol: string;
  onSymbolChange: (symbol: string) => void;
  locale?: string;
  loading?: boolean;
  defaultInterval?: BarInterval;
  prioritySymbols?: string[];
  trades?: Trade[];
}

export function FeaturedSpotlight({
  instruments,
  activeSymbol,
  onSymbolChange,
  locale = "zh-CN",
  loading,
  defaultInterval = "1d",
  prioritySymbols = [],
  trades = [],
}: FeaturedSpotlightProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const queryClient = useQueryClient();
  const { runWithProgress } = useSyncProgress();
  const earlierSyncRef = useRef(false);
  const [interval, setInterval] = useState<BarInterval>(defaultInterval);
  const [historyStartDate, setHistoryStartDate] = useState(() => daysAgo(365));

  const chartTheme = resolveChartTheme(preferences.theme);
  const chartColors = getChartColors(chartTheme);

  const orderQuery = useQuery({
    queryKey: ["featured-order"],
    queryFn: api.getFeaturedOrder,
  });

  const orderedInstruments = useMemo(() => {
    const order = orderQuery.data ?? [];
    return prioritizeInstruments(instruments, prioritySymbols, order);
  }, [instruments, orderQuery.data, prioritySymbols]);

  const selected =
    orderedInstruments.find((i) => i.symbol === activeSymbol) ?? orderedInstruments[0];
  const symbol = selected?.symbol ?? activeSymbol;

  const symbolTrades = useMemo(
    () => trades.filter((tr) => tr.symbol.toUpperCase() === symbol.toUpperCase()),
    [trades, symbol],
  );

  const quoteQuery = useQuery({
    queryKey: ["quote", symbol],
    queryFn: () => api.getQuote(symbol),
    enabled: !!symbol,
    staleTime: 30_000,
  });

  const historyQuery = useQuery({
    queryKey: ["featured-history", symbol, interval, historyStartDate],
    queryFn: () => api.getHistory({ symbol, interval, start: historyStartDate }),
    enabled: !!symbol,
    placeholderData: keepPreviousData,
  });

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: api.getWatchlists,
  });

  const watchlistId = watchlistsQuery.data?.[0]?.id;
  const inWatchlist =
    watchlistsQuery.data?.[0]?.symbols.includes(symbol.toUpperCase()) ?? false;

  const chartData = useMemo(
    () => (historyQuery.data ? barsToChartData(historyQuery.data) : []),
    [historyQuery.data],
  );

  const changePct = useMemo(() => {
    if (chartData.length < 2) return 0;
    const first = chartData[0].close;
    const last = chartData[chartData.length - 1].close;
    return first ? (last - first) / first : 0;
  }, [chartData]);

  const handleNeedEarlierData = useCallback(
    (earliestTime: number) => {
      const newStart = new Date(earliestTime * 1000);
      newStart.setFullYear(newStart.getFullYear() - 5);
      const iso = newStart.toISOString();
      if (iso >= historyStartDate || earlierSyncRef.current) return;

      earlierSyncRef.current = true;
      void runWithProgress(t("sync.loadingHistory", { symbol }), async (report, detail) => {
        try {
          await syncSymbolData(symbol, interval, false, report, iso, detail);
          setHistoryStartDate(iso);
        } finally {
          earlierSyncRef.current = false;
        }
      });
    },
    [historyStartDate, symbol, interval, runWithProgress, queryClient, t],
  );

  const reorderMutation = useMutation({
    mutationFn: api.setFeaturedOrder,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["featured-order"] }),
  });

  const watchlistMutation = useMutation({
    mutationFn: async (add: boolean) => {
      if (!watchlistId) throw new Error("No watchlist");
      if (add) return api.addWatchlistSymbol(watchlistId, symbol);
      return api.removeWatchlistSymbol(watchlistId, symbol);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["watchlists"] }),
  });

  const orderActionMutation = useMutation({
    mutationFn: async ({
      sym,
      action,
    }: {
      sym: string;
      action: "up" | "down" | "top" | "pin" | "unpin";
    }) => {
      const ids = orderedInstruments.map((i) => i.symbol);
      const idx = ids.indexOf(sym);
      if (idx < 0) return ids;
      if (action === "up" && idx > 0) {
        [ids[idx - 1], ids[idx]] = [ids[idx], ids[idx - 1]];
      } else if (action === "down" && idx < ids.length - 1) {
        [ids[idx], ids[idx + 1]] = [ids[idx + 1], ids[idx]];
      } else if (action === "top") {
        ids.splice(idx, 1);
        ids.unshift(sym);
      }
      return api.setFeaturedOrder(ids);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["featured-order"] }),
  });

  const orderMutation = useMutation({
    mutationFn: (side: "buy" | "sell") =>
      api.createOrder({ symbol, side, type: "market", volume: 10 }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["account"] });
      void queryClient.invalidateQueries({ queryKey: ["positions"] });
      void queryClient.invalidateQueries({ queryKey: ["trades"] });
    },
  });

  if (loading) return <LoadingSpinner size="sm" />;
  if (orderedInstruments.length === 0) return null;

  const listItems = orderedInstruments.map((inst) => ({
    id: inst.symbol,
    label: instrumentDisplayName(inst, locale),
    subLabel: inst.symbol,
  }));

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(220px,280px)_1fr]">
      <div className="flex max-h-[480px] flex-col gap-1 overflow-y-auto rounded-lg border border-border p-2">
        <p className="px-2 pb-1 text-[10px] text-muted-foreground">{t("instrument.contextMenuHint")}</p>
        <SortableSymbolList
          items={listItems}
          activeId={symbol}
          onSelect={onSymbolChange}
          onReorder={(ids) => reorderMutation.mutate(ids)}
          onAction={(sym, action) => orderActionMutation.mutate({ sym, action })}
        />
      </div>

      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-lg font-semibold">
              {selected ? instrumentDisplayName(selected, locale) : symbol}
            </div>
            <div className="text-sm text-muted-foreground">{symbol}</div>
            {quoteQuery.data && (
              <div className="mt-1 flex items-baseline gap-2">
                <span className="text-2xl font-bold tabular-nums">
                  {formatCurrency(quoteQuery.data.last, 2, locale)}
                </span>
                <span className={cn("text-sm tabular-nums", pnlClass(changePct))}>
                  {changePct >= 0 ? (
                    <TrendingUp className="mr-0.5 inline size-3.5" />
                  ) : (
                    <TrendingDown className="mr-0.5 inline size-3.5" />
                  )}
                  {formatPercent(changePct)}
                </span>
              </div>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={!watchlistId || watchlistMutation.isPending}
              onClick={() => watchlistMutation.mutate(!inWatchlist)}
            >
              {inWatchlist ? (
                <>
                  <Minus className="size-3.5" />
                  {t("instrument.removeWatchlist")}
                </>
              ) : (
                <>
                  <Plus className="size-3.5" />
                  {t("instrument.addWatchlist")}
                </>
              )}
            </Button>
            <Button
              size="sm"
              disabled={orderMutation.isPending}
              onClick={() => orderMutation.mutate("buy")}
            >
              <ShoppingCart className="size-3.5" />
              {t("common.buy")}
            </Button>
            <Button
              size="sm"
              variant="destructive"
              disabled={orderMutation.isPending}
              onClick={() => orderMutation.mutate("sell")}
            >
              {t("common.sell")}
            </Button>
          </div>
        </div>

        <div className="flex gap-1">
          {(["1d", "5m", "1m"] as BarInterval[]).map((iv) => (
            <Button
              key={iv}
              size="sm"
              variant={interval === iv ? "default" : "outline"}
              onClick={() => {
                setInterval(iv);
                setHistoryStartDate(
                  iv === "1m" ? daysAgo(7) : iv === "5m" ? daysAgo(60) : daysAgo(365),
                );
              }}
            >
              {iv}
            </Button>
          ))}
        </div>

        {historyQuery.isLoading && !historyQuery.data ? (
          <LoadingSpinner size="sm" />
        ) : (
          <ChartPanel
            data={chartData}
            interval={interval}
            theme={chartTheme}
            upColor={chartColors.up}
            downColor={chartColors.down}
            locale={locale}
            height={360}
            loading={historyQuery.isFetching}
            onNeedEarlierData={handleNeedEarlierData}
            symbol={symbol}
            trades={symbolTrades}
          />
        )}
      </div>
    </div>
  );
}
