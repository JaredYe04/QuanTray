import { useCallback, useMemo, useRef, useState } from "react";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { getChartColors, resolveChartTheme } from "@/lib/chartTheme";
import { daysAgo } from "@/lib/utils";
import type { BarInterval, CandlePoint } from "@/lib/types/market";
import { usePreferences } from "@/context/PreferencesContext";
import { useSyncProgress } from "@/context/SyncProgressContext";
import { syncSymbolData } from "@/lib/syncWithProgress";
import { ChartPanel } from "@/components/charts/ChartPanel";
import { MarketToolbar } from "@/components/instruments/MarketToolbar";
import { FeaturedSpotlight } from "@/components/instruments/FeaturedSpotlight";
import { WatchlistPanel } from "@/components/instruments/WatchlistPanel";
import { QuoteHeader } from "@/components/instruments/QuoteHeader";
import { LoadingSpinner } from "@/components/LoadingSpinner";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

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

function historyStart(interval: BarInterval): string {
  switch (interval) {
    case "1m":
      return daysAgo(7);
    case "5m":
      return daysAgo(60);
    case "1d":
      return daysAgo(365 * 2);
    case "1wk":
      return daysAgo(365 * 5);
    case "1mo":
      return daysAgo(365 * 10);
    default:
      return daysAgo(365);
  }
}

const CHART_INTERVALS: BarInterval[] = ["1m", "5m", "1d", "1wk", "1mo"];

export function Market() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const { runWithProgress } = useSyncProgress();
  const earlierSyncRef = useRef(false);
  const [symbol, setSymbol] = useState("AAPL");
  const [interval, setInterval] = useState<BarInterval>("1d");
  const [historyStartDate, setHistoryStartDate] = useState(() => historyStart("1d"));
  const [refreshing, setRefreshing] = useState(false);

  const chartTheme = resolveChartTheme(preferences.theme);
  const chartColors = getChartColors(chartTheme);

  const historyQuery = useQuery({
    queryKey: ["history", symbol, interval, historyStartDate],
    queryFn: () =>
      api.getHistory({
        symbol,
        interval,
        start: historyStartDate,
        refresh: true,
      }),
    placeholderData: keepPreviousData,
  });

  const quoteQuery = useQuery({
    queryKey: ["quote", symbol],
    queryFn: () => api.getQuote(symbol),
    refetchInterval: 10_000,
  });

  const instrumentQuery = useQuery({
    queryKey: ["symbol", symbol],
    queryFn: () => api.getSymbol(symbol),
  });

  const featuredQuery = useQuery({
    queryKey: ["symbols", "featured"],
    queryFn: () => api.getSymbols({ featured: true, limit: 16 }),
  });

  const tradesQuery = useQuery({
    queryKey: ["trades", symbol, historyStartDate],
    queryFn: () =>
      api.getTrades({
        start: historyStartDate,
        end: new Date().toISOString(),
      }),
  });

  const symbolTrades = useMemo(
    () =>
      (tradesQuery.data ?? []).filter(
        (tr) => tr.symbol.toUpperCase() === symbol.toUpperCase(),
      ),
    [tradesQuery.data, symbol],
  );

  const chartData = useMemo(
    () => (historyQuery.data ? barsToChartData(historyQuery.data) : []),
    [historyQuery.data],
  );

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
    [historyStartDate, symbol, interval, runWithProgress, t],
  );

  const onIntervalChange = (next: BarInterval) => {
    setInterval(next);
    setHistoryStartDate(historyStart(next));
  };

  const onSynced = () => {
    void queryClient.invalidateQueries({ queryKey: ["history", symbol] });
    void queryClient.invalidateQueries({ queryKey: ["quote", symbol] });
    void queryClient.invalidateQueries({ queryKey: ["trades"] });
  };

  const handleManualRefresh = async () => {
    setRefreshing(true);
    try {
      await runWithProgress(t("market.refreshing", { symbol }), async (report, detail) => {
        await syncSymbolData(symbol, interval, false, report, historyStartDate, detail);
      });
      onSynced();
    } finally {
      setRefreshing(false);
    }
  };

  const intervalLabel = (iv: BarInterval) => {
    switch (iv) {
      case "1m":
        return t("market.intervalIntraday");
      case "5m":
        return t("market.interval5m");
      case "1d":
        return t("market.intervalDaily");
      case "1wk":
        return t("market.intervalWeekly");
      case "1mo":
        return t("market.intervalMonthly");
      default:
        return iv;
    }
  };

  return (
    <div className="flex flex-col gap-5 p-5">
      <div>
        <h2>{t("market.title")}</h2>
        <p className="text-sm text-muted-foreground">{t("market.description")}</p>
      </div>

      <div className="grid gap-4 xl:grid-cols-[280px_1fr]">
        <WatchlistPanel activeSymbol={symbol} onSymbolSelect={setSymbol} />

        <Card>
          <CardHeader className="gap-4">
            <QuoteHeader
              instrument={instrumentQuery.data}
              quote={quoteQuery.data}
              locale={locale}
              actions={
                <Button
                  variant="outline"
                  size="sm"
                  disabled={refreshing}
                  onClick={() => void handleManualRefresh()}
                >
                  <RefreshCw className={refreshing ? "size-4 animate-spin" : "size-4"} />
                  {t("market.refresh")}
                </Button>
              }
            />
            <div className="flex flex-wrap gap-1">
              {CHART_INTERVALS.map((iv) => (
                <Button
                  key={iv}
                  size="sm"
                  variant={interval === iv ? "default" : "outline"}
                  onClick={() => onIntervalChange(iv)}
                >
                  {intervalLabel(iv)}
                </Button>
              ))}
            </div>
          </CardHeader>
          <CardContent>
            {historyQuery.isLoading && !historyQuery.data ? (
              <LoadingSpinner message={t("common.loading")} />
            ) : historyQuery.isError ? (
              <p className="py-8 text-center text-sm text-destructive">
                {t("market.loadError")}
              </p>
            ) : (
              <ChartPanel
                data={chartData}
                interval={interval}
                theme={chartTheme}
                upColor={chartColors.up}
                downColor={chartColors.down}
                locale={locale}
                loading={historyQuery.isFetching}
                onNeedEarlierData={handleNeedEarlierData}
                symbol={symbol}
                trades={symbolTrades}
              />
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("instrument.featured")}</CardTitle>
          <CardDescription>{t("instrument.featuredHint")}</CardDescription>
        </CardHeader>
        <CardContent>
          <FeaturedSpotlight
            instruments={featuredQuery.data ?? []}
            activeSymbol={symbol}
            onSymbolChange={setSymbol}
            locale={locale}
            loading={featuredQuery.isLoading}
            trades={tradesQuery.data ?? []}
          />
        </CardContent>
      </Card>

      <MarketToolbar
        symbol={symbol}
        onSymbolChange={setSymbol}
        interval={interval}
        onIntervalChange={onIntervalChange}
        onSynced={onSynced}
      />
    </div>
  );
}
