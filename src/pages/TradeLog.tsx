import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { formatCurrency, formatDateTime, pnlClass } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { LoadingSpinner } from "@/components/LoadingSpinner";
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
import { cn } from "@/lib/utils/cn";
import { daysAgo } from "@/lib/utils";

type RangePreset = "1w" | "1m" | "3m" | "6m" | "1y" | "custom";

const PRESET_DAYS: Record<Exclude<RangePreset, "custom">, number> = {
  "1w": 7,
  "1m": 30,
  "3m": 90,
  "6m": 180,
  "1y": 365,
};

function presetLabelKey(preset: Exclude<RangePreset, "custom">) {
  const map = {
    "1w": "tradeLog.preset1w",
    "1m": "tradeLog.preset1m",
    "3m": "tradeLog.preset3m",
    "6m": "tradeLog.preset6m",
    "1y": "tradeLog.preset1y",
  } as const;
  return map[preset];
}

export function TradeLog() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const [preset, setPreset] = useState<RangePreset>("1m");
  const [customStart, setCustomStart] = useState(() => daysAgo(30).slice(0, 10));
  const [customEnd, setCustomEnd] = useState(() => new Date().toISOString().slice(0, 10));

  const range = useMemo(() => {
    if (preset === "custom") {
      return {
        start: new Date(`${customStart}T00:00:00`).toISOString(),
        end: new Date(`${customEnd}T23:59:59`).toISOString(),
      };
    }
    const days = PRESET_DAYS[preset];
    return {
      start: daysAgo(days),
      end: new Date().toISOString(),
    };
  }, [preset, customStart, customEnd]);

  const tradesQuery = useQuery({
    queryKey: ["trades", range.start, range.end],
    queryFn: () => api.getTrades({ start: range.start, end: range.end }),
    refetchInterval: 30_000,
  });

  if (tradesQuery.isLoading) {
    return <LoadingSpinner message={t("tradeLog.loading")} />;
  }

  return (
    <div className="flex flex-col gap-5 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2>{t("tradeLog.title")}</h2>
          <p className="text-sm text-muted-foreground">{t("tradeLog.description")}</p>
        </div>
        <Button variant="outline" onClick={() => void tradesQuery.refetch()}>
          <RefreshCw className="size-4" />
          {t("tradeLog.refresh")}
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("tradeLog.rangeTitle")}</CardTitle>
          <CardDescription>{t("tradeLog.rangeHint")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="flex flex-wrap gap-2">
            {(Object.keys(PRESET_DAYS) as Array<Exclude<RangePreset, "custom">>).map((p) => (
              <Button
                key={p}
                size="sm"
                variant={preset === p ? "default" : "outline"}
                onClick={() => setPreset(p)}
              >
                {t(presetLabelKey(p))}
              </Button>
            ))}
            <Button
              size="sm"
              variant={preset === "custom" ? "default" : "outline"}
              onClick={() => setPreset("custom")}
            >
              {t("tradeLog.customRange")}
            </Button>
          </div>

          {preset === "custom" && (
            <div className="flex flex-wrap gap-4">
              <div className="flex flex-col gap-2">
                <Label htmlFor="trade-start">{t("tradeLog.startDate")}</Label>
                <Input
                  id="trade-start"
                  type="date"
                  value={customStart}
                  onChange={(e) => setCustomStart(e.target.value)}
                />
              </div>
              <div className="flex flex-col gap-2">
                <Label htmlFor="trade-end">{t("tradeLog.endDate")}</Label>
                <Input
                  id="trade-end"
                  type="date"
                  value={customEnd}
                  onChange={(e) => setCustomEnd(e.target.value)}
                />
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t("tradeLog.tableTitle")}</CardTitle>
          <CardDescription>
            {t("tradeLog.resultCount", { count: tradesQuery.data?.length ?? 0 })}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {tradesQuery.isError ? (
            <p className="text-sm text-destructive">{t("tradeLog.loadFailed")}</p>
          ) : (tradesQuery.data ?? []).length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("tradeLog.noTrades")}</p>
          ) : (
            <div className="overflow-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t("common.time")}</TableHead>
                    <TableHead>{t("common.symbol")}</TableHead>
                    <TableHead>{t("common.side")}</TableHead>
                    <TableHead className="text-right">{t("common.qty")}</TableHead>
                    <TableHead className="text-right">{t("common.price")}</TableHead>
                    <TableHead className="text-right">{t("common.commission")}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {(tradesQuery.data ?? []).map((trade) => (
                    <TableRow key={trade.trade_id}>
                      <TableCell className="whitespace-nowrap tabular-nums">
                        {formatDateTime(trade.timestamp, locale)}
                      </TableCell>
                      <TableCell className="font-medium">{trade.symbol}</TableCell>
                      <TableCell className={cn("capitalize", pnlClass(trade.side === "buy" ? 1 : -1))}>
                        {trade.side === "buy" ? t("common.buy") : t("common.sell")}
                      </TableCell>
                      <TableCell className="text-right tabular-nums">{trade.volume}</TableCell>
                      <TableCell className="text-right tabular-nums">
                        {formatCurrency(trade.price, 2, locale)}
                      </TableCell>
                      <TableCell className="text-right tabular-nums">
                        {formatCurrency(trade.commission, 2, locale)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
