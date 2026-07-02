import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Play } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "../lib/api";
import {
  formatCurrency,
  formatDateTime,
  formatPercent,
  pnlClass,
  toIsoDate,
} from "../lib/utils";
import { useSyncProgress } from "@/context/SyncProgressContext";
import { usePreferences } from "@/context/PreferencesContext";
import { syncSymbolData } from "@/lib/syncWithProgress";
import { SymbolPicker } from "@/components/instruments/SymbolPicker";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { strategyDisplayDescription, strategyDisplayName } from "@/lib/strategyI18n";
import type { BacktestResult, Trade } from "../lib/types";
import type { BarInterval } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";

const CHART_TOOLTIP_STYLE = {
  background: "var(--bg-secondary)",
  border: "1px solid var(--border)",
  borderRadius: 8,
  fontSize: 12,
};

const selectClassName =
  "flex h-8 w-full rounded-md border border-input bg-secondary px-2.5 py-1 text-xs text-foreground transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50";

function MetricTile({
  label,
  value,
  changeValue,
}: {
  label: string;
  value: string;
  changeValue?: number;
}) {
  return (
    <Card>
      <CardHeader className="pb-1">
        <CardDescription>{label}</CardDescription>
      </CardHeader>
      <CardContent>
        <div
          className={cn(
            "text-lg font-semibold tabular-nums",
            changeValue !== undefined ? pnlClass(changeValue) : "",
          )}
        >
          {value}
        </div>
      </CardContent>
    </Card>
  );
}

export function Backtest() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const { runWithProgress } = useSyncProgress();
  const locale = preferences.locale;
  const [symbol, setSymbol] = useState("AAPL");
  const [strategy, setStrategy] = useState("");
  const [interval, setInterval] = useState("1d");
  const [initialCash, setInitialCash] = useState(100_000);
  const [commissionRate, setCommissionRate] = useState(0.0002);
  const [startDate, setStartDate] = useState(() => {
    const d = new Date();
    d.setFullYear(d.getFullYear() - 1);
    return d.toISOString().slice(0, 10);
  });
  const [endDate, setEndDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [result, setResult] = useState<BacktestResult | null>(null);

  const strategiesQuery = useQuery({
    queryKey: ["strategies"],
    queryFn: api.getStrategies,
  });

  const selectedStrategy =
    strategiesQuery.data?.find((s) => s.name === strategy) ??
    strategiesQuery.data?.[0];

  useEffect(() => {
    if (!strategy && strategiesQuery.data?.[0]) {
      setStrategy(strategiesQuery.data[0].name);
    }
  }, [strategy, strategiesQuery.data]);

  const backtestMutation = useMutation({
    mutationFn: api.runBacktest,
    onSuccess: (data) => setResult(data),
  });

  const handleRun = () => {
    void runWithProgress(t("sync.preparingSymbol", { symbol }), async (report, detail) => {
      await syncSymbolData(symbol, interval as BarInterval, true, report, undefined, detail);
      backtestMutation.mutate({
        symbol,
        start: toIsoDate(new Date(startDate)),
        end: toIsoDate(new Date(endDate + "T23:59:59")),
        initial_cash: initialCash,
        commission_rate: commissionRate,
        interval,
        mode: "bar",
        strategy_name: strategy || selectedStrategy?.name || "double_ma",
        strategy_params: selectedStrategy?.params ?? {},
      });
    });
  };

  const equityData =
    result?.equity_curve.map((point) => ({
      date: new Date(point.timestamp).toLocaleDateString(
        locale === "zh-CN" ? "zh-CN" : "en-US",
      ),
      equity: point.equity,
    })) ?? [];

  return (
    <div className="flex flex-col gap-4 p-4">
      <div>
        <h2>{t("backtest.title")}</h2>
        <p className="text-xs text-muted-foreground">{t("backtest.description")}</p>
      </div>

      <div className="grid gap-3 xl:grid-cols-[minmax(280px,360px)_1fr]">
        <Card>
          <CardHeader>
            <CardTitle>{t("backtest.configuration")}</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label htmlFor="bt-strategy">{t("backtest.strategy")}</Label>
                <select
                  id="bt-strategy"
                  className={selectClassName}
                  value={strategy || selectedStrategy?.name || ""}
                  onChange={(e) => setStrategy(e.target.value)}
                  disabled={strategiesQuery.isLoading}
                >
                  {(strategiesQuery.data ?? []).map((s) => (
                    <option key={s.name} value={s.name}>
                      {strategyDisplayName(s.name, t)}
                    </option>
                  ))}
                </select>
                {selectedStrategy && (
                  <p className="text-[10px] text-muted-foreground">
                    {strategyDisplayDescription(
                      selectedStrategy.name,
                      selectedStrategy.description,
                      t,
                    )}
                  </p>
                )}
              </div>
              <div className="flex flex-col gap-1.5 sm:col-span-2">
                <Label htmlFor="bt-symbol">{t("instrument.pickSymbol")}</Label>
                <SymbolPicker value={symbol} onChange={(sym) => setSymbol(sym)} />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="bt-interval">{t("backtest.interval")}</Label>
                <select
                  id="bt-interval"
                  className={selectClassName}
                  value={interval}
                  onChange={(e) => setInterval(e.target.value)}
                >
                  <option value="1d">1d</option>
                  <option value="1h">1h</option>
                  <option value="5m">5m</option>
                </select>
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="bt-start">{t("backtest.startDate")}</Label>
                <Input
                  id="bt-start"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="bt-end">{t("backtest.endDate")}</Label>
                <Input
                  id="bt-end"
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="bt-cash">{t("backtest.initialCash")}</Label>
                <Input
                  id="bt-cash"
                  type="number"
                  value={initialCash}
                  onChange={(e) => setInitialCash(Number(e.target.value))}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="bt-commission">{t("backtest.commissionRate")}</Label>
                <Input
                  id="bt-commission"
                  type="number"
                  step="0.0001"
                  value={commissionRate}
                  onChange={(e) => setCommissionRate(Number(e.target.value))}
                />
              </div>
            </div>

            {selectedStrategy && Object.keys(selectedStrategy.params).length > 0 && (
              <div>
                <h4 className="mb-2 text-xs font-medium text-muted-foreground">
                  {t("backtest.strategyParams")}
                </h4>
                <div className="grid gap-1.5">
                  {Object.entries(selectedStrategy.params).map(([key, value]) => (
                    <div
                      key={key}
                      className="flex items-center justify-between rounded-md bg-secondary/60 px-2 py-1 text-xs"
                    >
                      <span className="text-muted-foreground">{key}</span>
                      <span className="font-medium tabular-nums">{String(value)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <Button onClick={handleRun} disabled={backtestMutation.isPending}>
              <Play className="size-3.5" />
              {backtestMutation.isPending ? t("backtest.running") : t("backtest.runBacktest")}
            </Button>

            {backtestMutation.isError && (
              <div className="rounded-md border border-destructive/30 bg-destructive/10 px-2.5 py-2 text-xs text-destructive">
                {t("backtest.backtestFailed", {
                  message: (backtestMutation.error as Error).message,
                })}
              </div>
            )}
          </CardContent>
        </Card>

        <div className="flex flex-col gap-3">
          {backtestMutation.isPending && (
            <LoadingSpinner message={t("backtest.runningBacktest")} />
          )}

          {result && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <MetricTile
                  label={t("backtest.totalReturn")}
                  value={formatPercent(result.metrics.total_return)}
                  changeValue={result.metrics.total_return}
                />
                <MetricTile
                  label={t("backtest.sharpeRatio")}
                  value={result.metrics.sharpe_ratio.toFixed(2)}
                />
                <MetricTile
                  label={t("backtest.maxDrawdown")}
                  value={formatPercent(result.metrics.max_drawdown)}
                  changeValue={-result.metrics.max_drawdown}
                />
                <MetricTile
                  label={t("backtest.winRate")}
                  value={formatPercent(result.metrics.win_rate)}
                />
                <MetricTile
                  label={t("backtest.totalTrades")}
                  value={String(result.metrics.total_trades)}
                />
                <MetricTile
                  label={t("backtest.finalEquity")}
                  value={formatCurrency(result.final_account.total_asset, 2, locale)}
                />
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>{t("backtest.equityCurve")}</CardTitle>
                </CardHeader>
                <CardContent>
                  <ResponsiveContainer width="100%" height={280}>
                    <AreaChart data={equityData}>
                      <defs>
                        <linearGradient id="btGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="var(--accent)" stopOpacity={0.3} />
                          <stop offset="95%" stopColor="var(--accent)" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                      <XAxis dataKey="date" stroke="var(--text-muted)" fontSize={11} />
                      <YAxis
                        stroke="var(--text-muted)"
                        fontSize={11}
                        tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`}
                      />
                      <Tooltip
                        contentStyle={CHART_TOOLTIP_STYLE}
                        formatter={(value: number) => [
                          formatCurrency(value, 2, locale),
                          t("dashboard.equity"),
                        ]}
                      />
                      <Area
                        type="monotone"
                        dataKey="equity"
                        stroke="var(--accent)"
                        fill="url(#btGradient)"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>{t("backtest.trades", { count: result.trades.length })}</CardTitle>
                </CardHeader>
                <CardContent className="p-0 pb-3">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>{t("common.time")}</TableHead>
                        <TableHead>{t("common.symbol")}</TableHead>
                        <TableHead>{t("common.side")}</TableHead>
                        <TableHead>{t("common.price")}</TableHead>
                        <TableHead>{t("common.qty")}</TableHead>
                        <TableHead>{t("common.commission")}</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {result.trades.length === 0 ? (
                        <TableRow>
                          <TableCell
                            colSpan={6}
                            className="h-16 text-center text-muted-foreground"
                          >
                            {t("backtest.noTradesGenerated")}
                          </TableCell>
                        </TableRow>
                      ) : (
                        result.trades.map((trade: Trade) => (
                          <TableRow key={trade.trade_id}>
                            <TableCell>{formatDateTime(trade.timestamp, locale)}</TableCell>
                            <TableCell className="font-medium">{trade.symbol}</TableCell>
                            <TableCell className={pnlClass(trade.side === "buy" ? 1 : -1)}>
                              {trade.side === "buy" ? t("common.buy") : t("common.sell")}
                            </TableCell>
                            <TableCell>{formatCurrency(trade.price, 2, locale)}</TableCell>
                            <TableCell>{trade.volume.toFixed(2)}</TableCell>
                            <TableCell>{formatCurrency(trade.commission, 2, locale)}</TableCell>
                          </TableRow>
                        ))
                      )}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </>
          )}

          {!result && !backtestMutation.isPending && (
            <Card>
              <CardContent className="py-12 text-center text-xs text-muted-foreground">
                {t("backtest.emptyState")}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
