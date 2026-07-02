import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, RefreshCw, Search } from "lucide-react";
import { useTranslation } from "react-i18next";
import { usePreferences } from "@/context/PreferencesContext";
import { useSyncProgress } from "@/context/SyncProgressContext";
import { api } from "@/lib/api";
import { syncSymbolData } from "@/lib/syncWithProgress";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { BarInterval } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";

interface SymbolSearchBarProps {
  symbol: string;
  onSymbolChange: (symbol: string) => void;
  interval?: BarInterval;
  onIntervalChange?: (interval: BarInterval) => void;
  showInterval?: boolean;
  onSynced?: () => void;
  className?: string;
  fullSyncDefault?: boolean;
}

export function SymbolSearchBar({
  symbol,
  onSymbolChange,
  interval = "1d",
  onIntervalChange,
  showInterval = true,
  onSynced,
  className,
  fullSyncDefault = false,
}: SymbolSearchBarProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const [searchInput, setSearchInput] = useState(symbol);
  const [assetFilter, setAssetFilter] = useState<string>("all");

  const symbolsQuery = useQuery({
    queryKey: ["symbols", searchInput, assetFilter],
    queryFn: () =>
      api.getSymbols({
        search: searchInput.length >= 1 ? searchInput : undefined,
        asset_class: assetFilter === "all" ? undefined : assetFilter,
        limit: 12,
      }),
    staleTime: 60_000,
  });

  const { runWithProgress } = useSyncProgress();

  const syncMutation = useMutation({
    mutationFn: () =>
      runWithProgress(
        t("sync.fetching", { symbol: searchInput.toUpperCase() }),
        (report, detail) =>
          syncSymbolData(
            searchInput.toUpperCase(),
            interval,
            fullSyncDefault,
            report,
            undefined,
            detail,
          ),
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["history"] });
      queryClient.invalidateQueries({ queryKey: ["quote"] });
      onSymbolChange(searchInput.toUpperCase());
      onSynced?.();
    },
  });

  const handleSearch = () => {
    const sym = searchInput.trim().toUpperCase();
    if (!sym) return;
    onSymbolChange(sym);
    syncMutation.mutate();
  };

  return (
    <div className={cn("flex flex-col gap-3", className)}>
      <div className="flex flex-wrap items-end gap-2">
        <div className="flex min-w-[200px] flex-1 flex-col gap-1.5">
          <label className="text-sm font-medium text-muted-foreground">
            {t("search.symbolLabel")}
          </label>
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Input
                className="h-10 pr-10 text-sm"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                placeholder={t("search.placeholder")}
              />
              <button
                type="button"
                className="absolute right-2 top-1/2 flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground disabled:opacity-50"
                onClick={handleSearch}
                disabled={syncMutation.isPending || !searchInput.trim()}
                aria-label={t("search.sync")}
              >
                {syncMutation.isPending ? (
                  <RefreshCw className="size-4 animate-spin" />
                ) : (
                  <Search className="size-4" />
                )}
              </button>
            </div>
            <Button
              type="button"
              className="h-10 px-4"
              onClick={handleSearch}
              disabled={syncMutation.isPending || !searchInput.trim()}
            >
              {syncMutation.isPending ? (
                <RefreshCw className="size-4 animate-spin" />
              ) : (
                <Download className="size-4" />
              )}
              <span className="ml-1.5">{t("search.sync")}</span>
            </Button>
          </div>
        </div>

        {showInterval && onIntervalChange && (
          <div className="flex w-[140px] flex-col gap-1.5">
            <label className="text-sm font-medium text-muted-foreground">
              {t("search.interval")}
            </label>
            <Select value={interval} onValueChange={(v) => onIntervalChange(v as BarInterval)}>
              <SelectTrigger className="h-10 text-sm">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="1m">{t("market.intervalIntraday")}</SelectItem>
                <SelectItem value="5m">{t("market.interval5m")}</SelectItem>
                <SelectItem value="1d">{t("market.intervalDaily")}</SelectItem>
                <SelectItem value="1wk">{t("market.intervalWeekly")}</SelectItem>
                <SelectItem value="1mo">{t("market.intervalMonthly")}</SelectItem>
              </SelectContent>
            </Select>
          </div>
        )}

        <div className="flex w-[140px] flex-col gap-1.5">
          <label className="text-sm font-medium text-muted-foreground">
            {t("search.assetClass")}
          </label>
          <Select value={assetFilter} onValueChange={setAssetFilter}>
            <SelectTrigger className="h-10 text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">{t("search.allAssets")}</SelectItem>
              <SelectItem value="stock">{t("search.stocks")}</SelectItem>
              <SelectItem value="etf">{t("search.etfs")}</SelectItem>
              <SelectItem value="index">{t("search.indices")}</SelectItem>
              <SelectItem value="fund">{t("search.funds")}</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {symbolsQuery.data && symbolsQuery.data.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {symbolsQuery.data.map((item) => (
            <Button
              key={item.symbol}
              type="button"
              variant={symbol === item.symbol ? "default" : "outline"}
              size="sm"
              className="h-9 text-sm"
              onClick={() => {
                setSearchInput(item.symbol);
                onSymbolChange(item.symbol);
              }}
            >
              <span className="max-w-[160px] truncate font-semibold">
                {locale === "zh-CN" && item.name_zh ? item.name_zh : item.name_en || item.name || item.symbol}
              </span>
              <span className="ml-1.5 shrink-0 text-xs opacity-70">{item.symbol}</span>
            </Button>
          ))}
        </div>
      )}

      {syncMutation.isSuccess && (
        <p className="text-sm text-muted-foreground">
          {syncMutation.data.source === "demo"
            ? t("search.syncDemo", { source: syncMutation.data.source })
            : t("search.syncSuccess", {
                count: syncMutation.data.bars_synced,
                source: syncMutation.data.source,
              })}
        </p>
      )}
      {syncMutation.isError && (
        <p className="text-sm text-destructive">{(syncMutation.error as Error).message}</p>
      )}
    </div>
  );
}
