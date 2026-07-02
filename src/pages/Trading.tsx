import { useCallback, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Trash2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "../lib/api";
import { useMarketWs } from "../lib/ws";
import {
  formatCurrency,
  formatDateTime,
  pnlClass,
} from "../lib/utils";
import { usePreferences } from "../context/PreferencesContext";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { SymbolSearchBar } from "@/components/SymbolSearchBar";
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Order, OrderSide, OrderType, Position, Trade } from "../lib/types";
import { cn } from "@/lib/utils/cn";

const OPEN_STATUSES = new Set(["pending", "submitted", "partial"]);

export function Trading() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const [symbol, setSymbol] = useState("AAPL");
  const [side, setSide] = useState<OrderSide>("buy");
  const [orderType, setOrderType] = useState<OrderType>("market");
  const [volume, setVolume] = useState(10);
  const [price, setPrice] = useState<number | "">("");
  const [trackedOrders, setTrackedOrders] = useState<Order[]>([]);

  const positionsQuery = useQuery({
    queryKey: ["positions"],
    queryFn: api.getPositions,
    refetchInterval: 10_000,
  });

  const tradesQuery = useQuery({
    queryKey: ["trades"],
    queryFn: () => api.getTrades(),
    refetchInterval: 10_000,
  });

  const accountQuery = useQuery({
    queryKey: ["account"],
    queryFn: api.getAccount,
    refetchInterval: 10_000,
  });

  const quoteQuery = useQuery({
    queryKey: ["quote", symbol],
    queryFn: () => api.getQuote(symbol),
    enabled: !!symbol,
    refetchInterval: 30_000,
  });

  const onOrderUpdate = useCallback(
    (order: Order) => {
      setTrackedOrders((prev) => {
        const idx = prev.findIndex((o) => o.order_id === order.order_id);
        if (idx >= 0) {
          const next = [...prev];
          next[idx] = order;
          return next;
        }
        return [order, ...prev];
      });
      queryClient.invalidateQueries({ queryKey: ["positions"] });
      queryClient.invalidateQueries({ queryKey: ["trades"] });
      queryClient.invalidateQueries({ queryKey: ["account"] });
    },
    [queryClient],
  );

  useMarketWs({ onOrderUpdate });

  const orderMutation = useMutation({
    mutationFn: api.createOrder,
    onSuccess: (order) => {
      setTrackedOrders((prev) => [order, ...prev]);
      queryClient.invalidateQueries({ queryKey: ["positions"] });
      queryClient.invalidateQueries({ queryKey: ["trades"] });
      queryClient.invalidateQueries({ queryKey: ["account"] });
    },
  });

  const cancelMutation = useMutation({
    mutationFn: api.cancelOrder,
    onSuccess: (order) => {
      setTrackedOrders((prev) =>
        prev.map((o) => (o.order_id === order.order_id ? order : o)),
      );
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    orderMutation.mutate({
      symbol: symbol.toUpperCase(),
      side,
      type: orderType,
      volume,
      ...(orderType === "limit" && price !== "" ? { price: Number(price) } : {}),
    });
  };

  const handleRefresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["positions"] });
    void queryClient.invalidateQueries({ queryKey: ["trades"] });
    void queryClient.invalidateQueries({ queryKey: ["account"] });
    void queryClient.invalidateQueries({ queryKey: ["quote", symbol] });
  };

  const openOrders = trackedOrders.filter((o) => OPEN_STATUSES.has(o.status));
  const positions = positionsQuery.data ?? [];
  const trades = [...(tradesQuery.data ?? [])].reverse();

  return (
    <div className="flex flex-col gap-5 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2>{t("trading.title")}</h2>
          <p className="text-sm text-muted-foreground">{t("trading.description")}</p>
        </div>
        <Button variant="outline" onClick={handleRefresh} className="shrink-0">
          <RefreshCw className="size-4" />
          {t("trading.refresh")}
        </Button>
      </div>

      <SymbolSearchBar
        symbol={symbol}
        onSymbolChange={setSymbol}
        showInterval={false}
        onSynced={() => {
          void queryClient.invalidateQueries({ queryKey: ["quote", symbol] });
        }}
      />

      <div className="grid gap-4 xl:grid-cols-[minmax(280px,360px)_1fr]">
        <div className="flex flex-col gap-4">
          {quoteQuery.data && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">{t("trading.currentQuote")}</CardTitle>
                <CardDescription>{symbol}</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">
                  {formatCurrency(quoteQuery.data.last, 2, locale)}
                </div>
                <p className="mt-1 text-sm text-muted-foreground">
                  {t("trading.lastPrice")} · {quoteQuery.data.source}
                </p>
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle>{t("trading.newOrder")}</CardTitle>
              {accountQuery.data && (
                <CardDescription>
                  {t("trading.cash", {
                    amount: formatCurrency(accountQuery.data.cash_balance, 2, locale),
                  })}
                </CardDescription>
              )}
            </CardHeader>
            <CardContent>
              <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
                <div className="flex flex-col gap-2">
                  <Label htmlFor="order-symbol">{t("trading.symbol")}</Label>
                  <Input
                    id="order-symbol"
                    value={symbol}
                    onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="flex flex-col gap-2">
                    <Label>{t("trading.side")}</Label>
                    <Select value={side} onValueChange={(v) => setSide(v as OrderSide)}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="buy">{t("common.buy")}</SelectItem>
                        <SelectItem value="sell">{t("common.sell")}</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="flex flex-col gap-2">
                    <Label>{t("trading.type")}</Label>
                    <Select
                      value={orderType}
                      onValueChange={(v) => setOrderType(v as OrderType)}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="market">{t("trading.market")}</SelectItem>
                        <SelectItem value="limit">{t("trading.limit")}</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="flex flex-col gap-2">
                    <Label htmlFor="order-volume">{t("trading.quantity")}</Label>
                    <Input
                      id="order-volume"
                      type="number"
                      min={1}
                      value={volume}
                      onChange={(e) => setVolume(Number(e.target.value))}
                      required
                    />
                  </div>
                  {orderType === "limit" && (
                    <div className="flex flex-col gap-2">
                      <Label htmlFor="order-price">{t("trading.limitPrice")}</Label>
                      <Input
                        id="order-price"
                        type="number"
                        step="0.01"
                        value={price}
                        onChange={(e) =>
                          setPrice(e.target.value === "" ? "" : Number(e.target.value))
                        }
                        required
                      />
                    </div>
                  )}
                </div>
                <Button
                  type="submit"
                  variant={side === "buy" ? "default" : "destructive"}
                  disabled={orderMutation.isPending}
                  className="w-full"
                  size="lg"
                >
                  {orderMutation.isPending
                    ? t("trading.submitting")
                    : side === "buy"
                      ? t("trading.submitBuy", { symbol })
                      : t("trading.submitSell", { symbol })}
                </Button>
                {orderMutation.isError && (
                  <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
                    {t("trading.orderFailed", {
                      message: (orderMutation.error as Error).message,
                    })}
                  </div>
                )}
              </form>
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-4">
          <Card>
            <CardHeader>
              <CardTitle>{t("trading.positions")}</CardTitle>
            </CardHeader>
            <CardContent className="p-0 pb-3">
              {positionsQuery.isLoading ? (
                <div className="px-4 pb-4">
                  <LoadingSpinner size="sm" />
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("common.symbol")}</TableHead>
                      <TableHead>{t("common.qty")}</TableHead>
                      <TableHead>{t("dashboard.avgPrice")}</TableHead>
                      <TableHead>{t("trading.unrealizedPnl")}</TableHead>
                      <TableHead>{t("trading.realizedPnl")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {positions.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={5}
                          className="h-20 text-center text-muted-foreground"
                        >
                          {t("trading.noOpenPositions")}
                        </TableCell>
                      </TableRow>
                    ) : (
                      positions.map((p: Position) => (
                        <TableRow key={p.symbol}>
                          <TableCell className="font-medium">{p.symbol}</TableCell>
                          <TableCell>{p.volume.toFixed(2)}</TableCell>
                          <TableCell>{formatCurrency(p.avg_price, 2, locale)}</TableCell>
                          <TableCell className={cn("tabular-nums", pnlClass(p.pnl))}>
                            {formatCurrency(p.pnl, 2, locale)}
                          </TableCell>
                          <TableCell className={cn("tabular-nums", pnlClass(p.realized_pnl))}>
                            {formatCurrency(p.realized_pnl, 2, locale)}
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{t("trading.openOrders")}</CardTitle>
            </CardHeader>
            <CardContent className="p-0 pb-3">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t("common.symbol")}</TableHead>
                    <TableHead>{t("common.side")}</TableHead>
                    <TableHead>{t("common.type")}</TableHead>
                    <TableHead>{t("common.status")}</TableHead>
                    <TableHead>{t("common.qty")}</TableHead>
                    <TableHead>{t("common.price")}</TableHead>
                    <TableHead className="w-12" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {openOrders.length === 0 ? (
                    <TableRow>
                      <TableCell
                        colSpan={7}
                        className="h-20 text-center text-muted-foreground"
                      >
                        {t("trading.noOpenOrders")}
                      </TableCell>
                    </TableRow>
                  ) : (
                    openOrders.map((o) => (
                      <TableRow key={o.order_id}>
                        <TableCell className="font-medium">{o.symbol}</TableCell>
                        <TableCell className={pnlClass(o.side === "buy" ? 1 : -1)}>
                          {o.side === "buy" ? t("common.buy") : t("common.sell")}
                        </TableCell>
                        <TableCell>{o.type}</TableCell>
                        <TableCell>{o.status}</TableCell>
                        <TableCell>{o.volume.toFixed(2)}</TableCell>
                        <TableCell>
                          {o.price
                            ? formatCurrency(o.price, 2, locale)
                            : t("common.market")}
                        </TableCell>
                        <TableCell>
                          {OPEN_STATUSES.has(o.status) && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => cancelMutation.mutate(o.order_id)}
                              title={t("trading.cancelOrder")}
                            >
                              <Trash2 className="size-4" />
                            </Button>
                          )}
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{t("trading.tradeHistory")}</CardTitle>
            </CardHeader>
            <CardContent className="p-0 pb-3">
              {tradesQuery.isLoading ? (
                <div className="px-4 pb-4">
                  <LoadingSpinner size="sm" />
                </div>
              ) : tradesQuery.isError ? (
                <div className="mx-4 mb-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
                  {t("trading.failedToLoadTrades")}
                </div>
              ) : (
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
                    {trades.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={6}
                          className="h-20 text-center text-muted-foreground"
                        >
                          {t("trading.noTradesYet")}
                        </TableCell>
                      </TableRow>
                    ) : (
                      trades.map((trade: Trade) => (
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
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
