import type { ComponentType } from "react";
import { useCallback, useMemo, useState } from "react";
import { useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, DollarSign, RefreshCw, TrendingUp, Wallet } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "../lib/api";
import { formatCurrency, formatDateTime, formatPercent, pnlClass } from "../lib/utils";
import { usePreferences } from "../context/PreferencesContext";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { MarketToolbar } from "@/components/instruments/MarketToolbar";
import { FeaturedSpotlight } from "@/components/instruments/FeaturedSpotlight";
import { InstrumentGrid } from "@/components/instruments/InstrumentGrid";
import { WatchlistPanel } from "@/components/instruments/WatchlistPanel";
import { QuoteHeader } from "@/components/instruments/QuoteHeader";
import { EquityCurveChart } from "@/components/charts/EquityCurveChart";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { AlertEvent, Position } from "../lib/types";
import type { BarInterval } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";
import { daysAgo } from "@/lib/utils";
import { FitText } from "@/components/ui/FitText";

function MetricTile({
  label,
  value,
  change,
  changeValue,
  subChange,
  subChangeValue,
  icon: Icon,
  loading,
}: {
  label: string;
  value: string;
  change?: string;
  changeValue?: number;
  subChange?: string;
  subChangeValue?: number;
  icon?: ComponentType<{ className?: string }>;
  loading?: boolean;
}) {
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0 pb-1">
        <CardDescription className="text-sm">{label}</CardDescription>
        {Icon && <Icon className="size-5 text-muted-foreground" />}
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="h-9 animate-pulse rounded-md bg-muted" />
        ) : (
          <>
            <div className="text-xl font-semibold tabular-nums">{value}</div>
            {change && (
              <FitText
                className={cn(
                  "mt-1 text-sm",
                  changeValue !== undefined ? pnlClass(changeValue) : "text-muted-foreground",
                )}
              >
                {change}
              </FitText>
            )}
            {subChange && (
              <FitText
                className={cn(
                  "mt-0.5 text-xs",
                  subChangeValue !== undefined ? pnlClass(subChangeValue) : "text-muted-foreground",
                )}
              >
                {subChange}
              </FitText>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

export function Dashboard() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const [chartSymbol, setChartSymbol] = useState("SPY");
  const [interval] = useState<BarInterval>("1d");

  const accountQuery = useQuery({
    queryKey: ["account"],
    queryFn: api.getAccount,
    refetchInterval: 15_000,
  });

  const alertsQuery = useQuery({
    queryKey: ["alerts"],
    queryFn: api.getAlerts,
    refetchInterval: 30_000,
  });

  const featuredQuery = useQuery({
    queryKey: ["symbols", "featured"],
    queryFn: () => api.getSymbols({ featured: true, limit: 24 }),
  });

  const accountsQuery = useQuery({
    queryKey: ["simulated-accounts"],
    queryFn: api.getSimulatedAccounts,
  });

  const activeAccount = accountsQuery.data?.find((a) => a.is_active);

  const boundSymbols = useMemo(() => {
    const syms: string[] = [];
    const seen = new Set<string>();
    for (const pos of accountQuery.data?.positions ?? []) {
      const s = pos.symbol.toUpperCase();
      if (!seen.has(s)) {
        seen.add(s);
        syms.push(pos.symbol);
      }
    }
    if (activeAccount?.seed_symbol) {
      const s = activeAccount.seed_symbol.toUpperCase();
      if (!seen.has(s)) {
        seen.add(s);
        syms.push(activeAccount.seed_symbol);
      }
    }
    return syms;
  }, [accountQuery.data?.positions, activeAccount?.seed_symbol]);

  const boundInstrumentsQuery = useQuery({
    queryKey: ["symbols", "bound", boundSymbols.join(",")],
    queryFn: async () => {
      const results = await Promise.all(
        boundSymbols.map((sym) => api.getSymbol(sym).catch(() => null)),
      );
      return results.filter(Boolean) as NonNullable<(typeof results)[number]>[];
    },
    enabled: boundSymbols.length > 0,
  });

  const featuredInstruments = useMemo(() => {
    const bySym = new Map((featuredQuery.data ?? []).map((i) => [i.symbol, i]));
    for (const inst of boundInstrumentsQuery.data ?? []) {
      bySym.set(inst.symbol, inst);
    }
    return [...bySym.values()];
  }, [featuredQuery.data, boundInstrumentsQuery.data]);

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: api.getWatchlists,
  });

  const watchlistSymbols = watchlistsQuery.data?.[0]?.symbols ?? [];

  const watchlistInstrumentsQuery = useQuery({
    queryKey: ["symbols", "watchlist", watchlistSymbols.join(",")],
    queryFn: async () => {
      const results = await Promise.all(
        watchlistSymbols.map((sym) => api.getSymbol(sym).catch(() => null)),
      );
      return results.filter(Boolean) as NonNullable<(typeof results)[number]>[];
    },
    enabled: watchlistSymbols.length > 0,
  });

  const quoteQueries = useQueries({
    queries: [...new Set([chartSymbol, ...watchlistSymbols.slice(0, 12)])].map((sym) => ({
      queryKey: ["quote", sym],
      queryFn: () => api.getQuote(sym),
      staleTime: 30_000,
    })),
  });

  const quotesMap = useMemo(() => {
    const map: Record<string, (typeof quoteQueries)[0]["data"]> = {};
    quoteQueries.forEach((q, i) => {
      const sym = [...new Set([chartSymbol, ...watchlistSymbols.slice(0, 12)])][i];
      if (sym && q.data) map[sym] = q.data;
    });
    return map;
  }, [quoteQueries, chartSymbol, watchlistSymbols]);

  const instrumentQuery = useQuery({
    queryKey: ["symbol", chartSymbol],
    queryFn: () => api.getSymbol(chartSymbol),
  });

  const equityQuery = useQuery({
    queryKey: ["equity-history"],
    queryFn: () => api.getEquityHistory({ start: daysAgo(365) }),
    refetchInterval: 30_000,
  });

  const tradesQuery = useQuery({
    queryKey: ["trades"],
    queryFn: () => api.getTrades(),
  });

  const account = accountQuery.data;
  const totalPnl = account?.positions.reduce((sum, p) => sum + p.pnl, 0) ?? 0;
  const recentAlerts = (alertsQuery.data ?? []).slice(-5).reverse();

  const handleRefresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["account"] });
    void queryClient.invalidateQueries({ queryKey: ["alerts"] });
    void queryClient.invalidateQueries({ queryKey: ["equity-history"] });
    void queryClient.invalidateQueries({ queryKey: ["quote"] });
    void queryClient.invalidateQueries({ queryKey: ["symbols"] });
  };

  const onSynced = useCallback(() => {
    void queryClient.invalidateQueries({ queryKey: ["quote", chartSymbol] });
    void queryClient.invalidateQueries({ queryKey: ["sparkline"] });
  }, [queryClient, chartSymbol]);

  if (accountQuery.isLoading) {
    return <LoadingSpinner message={t("dashboard.loading")} />;
  }

  return (
    <div className="flex flex-col gap-5 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2>{t("dashboard.title")}</h2>
          <p className="text-sm text-muted-foreground">{t("dashboard.description")}</p>
        </div>
        <Button variant="outline" onClick={handleRefresh} className="shrink-0">
          <RefreshCw className="size-4" />
          {t("dashboard.refresh")}
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
        <MetricTile
          label={t("dashboard.totalAssets")}
          value={account ? formatCurrency(account.total_asset, 2, locale) : "—"}
          change={
            account?.daily_pnl != null
              ? `${formatCurrency(account.daily_pnl, 2, locale)} (${formatPercent(account.daily_pnl_pct ?? 0)}) · T`
              : undefined
          }
          changeValue={account?.daily_pnl}
          subChange={
            account?.prev_daily_pnl != null
              ? `${formatCurrency(account.prev_daily_pnl, 2, locale)} (${formatPercent(account.prev_daily_pnl_pct ?? 0)}) · T-1`
              : undefined
          }
          subChangeValue={account?.prev_daily_pnl}
          icon={Wallet}
          loading={accountQuery.isLoading}
        />
        <MetricTile
          label={t("dashboard.initialCash")}
          value={
            account?.initial_cash != null
              ? formatCurrency(account.initial_cash, 2, locale)
              : "—"
          }
          change={
            account?.total_return_pct != null
              ? `${t("dashboard.totalReturn")}: ${formatPercent(account.total_return_pct)}`
              : undefined
          }
          changeValue={account?.total_return_pct}
          icon={DollarSign}
          loading={accountQuery.isLoading}
        />
        <MetricTile
          label={t("dashboard.annualReturn")}
          value={
            account?.annual_return_pct != null
              ? formatPercent(account.annual_return_pct)
              : "—"
          }
          changeValue={account?.annual_return_pct}
          change={
            account?.annual_return_pct != null ? t("dashboard.annualReturnHint") : undefined
          }
          icon={TrendingUp}
          loading={accountQuery.isLoading}
        />
        <MetricTile
          label={t("dashboard.cashBalance")}
          value={account ? formatCurrency(account.cash_balance, 2, locale) : "—"}
          icon={DollarSign}
          loading={accountQuery.isLoading}
        />
        <MetricTile
          label={t("dashboard.unrealizedPnl")}
          value={formatCurrency(totalPnl, 2, locale)}
          changeValue={totalPnl}
          change={
            totalPnl >= 0
              ? `▲ ${t("dashboard.openPositionsHint")}`
              : `▼ ${t("dashboard.openPositionsHint")}`
          }
          icon={TrendingUp}
          loading={accountQuery.isLoading}
        />
        <MetricTile
          label={t("dashboard.positions")}
          value={String(account?.positions.length ?? 0)}
          change={t("dashboard.recentAlertsHint", { count: recentAlerts.length })}
          icon={AlertTriangle}
          loading={accountQuery.isLoading}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("instrument.featured")}</CardTitle>
          <CardDescription>{t("instrument.featuredHint")}</CardDescription>
        </CardHeader>
        <CardContent>
          {featuredQuery.isLoading ? (
            <LoadingSpinner size="sm" />
          ) : (
            <FeaturedSpotlight
              instruments={featuredInstruments}
              activeSymbol={chartSymbol}
              onSymbolChange={setChartSymbol}
              locale={locale}
              prioritySymbols={boundSymbols}
              trades={tradesQuery.data ?? []}
            />
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
        <WatchlistPanel activeSymbol={chartSymbol} onSymbolSelect={setChartSymbol} />
        <Card>
          <CardHeader>
            <CardTitle>{t("dashboard.watchlistQuotes")}</CardTitle>
          </CardHeader>
          <CardContent>
            {watchlistInstrumentsQuery.isLoading ? (
              <LoadingSpinner size="sm" />
            ) : (
              <InstrumentGrid
                instruments={watchlistInstrumentsQuery.data ?? []}
                quotes={quotesMap}
                activeSymbol={chartSymbol}
                locale={locale}
                onSelect={setChartSymbol}
                columns={3}
              />
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <QuoteHeader
            instrument={instrumentQuery.data}
            quote={quotesMap[chartSymbol]}
            locale={locale}
          />
        </CardHeader>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t("dashboard.equityCurve")}</CardTitle>
          <CardDescription>{t("dashboard.equityCurveSubtitle")}</CardDescription>
        </CardHeader>
        <CardContent>
          {equityQuery.isLoading ? (
            <LoadingSpinner size="sm" />
          ) : (
            <EquityCurveChart
              data={equityQuery.data ?? []}
              trades={tradesQuery.data ?? []}
              locale={locale}
            />
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
        <Card>
          <CardHeader>
            <CardTitle>{t("dashboard.recentAlerts")}</CardTitle>
          </CardHeader>
          <CardContent>
            {recentAlerts.length === 0 ? (
              <p className="py-6 text-center text-sm text-muted-foreground">
                {t("dashboard.noAlertsYet")}
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                {recentAlerts.map((alert: AlertEvent) => (
                  <li
                    key={alert.id}
                    className="rounded-lg border border-border bg-secondary/50 px-3 py-2.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium uppercase text-muted-foreground">
                        {alert.level}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {formatDateTime(alert.timestamp, locale)}
                      </span>
                    </div>
                    <p className="mt-1 text-sm">{alert.message}</p>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {account && account.positions.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>{t("dashboard.openPositions")}</CardTitle>
          </CardHeader>
          <CardContent className="p-0 pb-3">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>{t("common.symbol")}</TableHead>
                  <TableHead>{t("common.qty")}</TableHead>
                  <TableHead>{t("dashboard.avgPrice")}</TableHead>
                  <TableHead className="text-right">{t("dashboard.pnl")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {account.positions.map((p: Position) => (
                  <TableRow key={p.symbol}>
                    <TableCell className="font-medium">{p.symbol}</TableCell>
                    <TableCell>{p.volume.toFixed(2)}</TableCell>
                    <TableCell>{formatCurrency(p.avg_price, 2, locale)}</TableCell>
                    <TableCell className={cn("text-right tabular-nums", pnlClass(p.pnl))}>
                      {formatCurrency(p.pnl, 2, locale)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      <MarketToolbar
        symbol={chartSymbol}
        onSymbolChange={setChartSymbol}
        interval={interval}
        showInterval={false}
        onSynced={onSynced}
      />
    </div>
  );
}
