import { useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { Check, Plus, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { formatPercent } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { InstrumentCard } from "@/components/instruments/InstrumentCard";
import { SymbolPicker } from "@/components/instruments/SymbolPicker";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils/cn";
import type { Instrument } from "@/lib/types/market";
import { daysAgo } from "@/lib/utils";

interface PortfolioSymbolPickerProps {
  selected: string[];
  onChange: (symbols: string[]) => void;
  max?: number;
  className?: string;
}

export function PortfolioSymbolPicker({
  selected,
  onChange,
  max = 8,
  className,
}: PortfolioSymbolPickerProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const [previewSymbol, setPreviewSymbol] = useState<string | null>(null);

  const instrumentsQuery = useQueries({
    queries: selected.map((sym) => ({
      queryKey: ["symbol", sym],
      queryFn: () => api.getSymbol(sym),
      staleTime: 60_000,
    })),
  });

  const selectedInstruments = useMemo(
    () =>
      instrumentsQuery
        .map((q) => q.data)
        .filter(Boolean) as Instrument[],
    [instrumentsQuery],
  );

  const preview = previewSymbol ?? selected[0] ?? null;

  const previewInstrumentQuery = useQuery({
    queryKey: ["symbol", preview],
    queryFn: () => api.getSymbol(preview!),
    enabled: !!preview,
  });

  const previewHistoryQuery = useQuery({
    queryKey: ["portfolio-preview-history", preview],
    queryFn: () => api.getHistory({ symbol: preview!, interval: "1d", start: daysAgo(365) }),
    enabled: !!preview,
  });

  const previewQuoteQuery = useQuery({
    queryKey: ["quote", preview],
    queryFn: () => api.getQuote(preview!),
    enabled: !!preview,
  });

  const sparkline = useMemo(
    () => (previewHistoryQuery.data ?? []).map((b) => b.close),
    [previewHistoryQuery.data],
  );

  const annualReturn = useMemo(() => {
    const closes = previewHistoryQuery.data ?? [];
    if (closes.length < 2) return null;
    const first = closes[0].close;
    const last = closes[closes.length - 1].close;
    if (!first) return null;
    const total = (last - first) / first;
    const spanDays = Math.max(
      (new Date(closes[closes.length - 1].timestamp).getTime() -
        new Date(closes[0].timestamp).getTime()) /
        86_400_000,
      1,
    );
    const years = spanDays / 365.25;
    return years > 0 ? (1 + total) ** (1 / years) - 1 : total;
  }, [previewHistoryQuery.data]);

  const toggle = (sym: string) => {
    const upper = sym.toUpperCase();
    if (selected.includes(upper)) {
      onChange(selected.filter((s) => s !== upper));
      if (previewSymbol === upper) setPreviewSymbol(null);
      return;
    }
    if (selected.length >= max) return;
    onChange([...selected, upper]);
    setPreviewSymbol(upper);
  };

  const addFromSearch = (sym: string, inst?: Instrument) => {
    toggle(sym);
    if (inst) setPreviewSymbol(inst.symbol);
  };

  return (
    <div className={cn("flex flex-col gap-3", className)}>
      <SymbolPicker
        value=""
        onChange={addFromSearch}
        placeholder={t("account.searchPortfolio")}
      />

      {previewInstrumentQuery.data && (
        <div className="rounded-xl border border-border bg-secondary/20 p-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-muted-foreground">
              {t("account.symbolPreview")}
            </span>
            {annualReturn != null && (
              <span className="text-xs tabular-nums text-muted-foreground">
                {t("account.annualReturn")}: {formatPercent(annualReturn)}
              </span>
            )}
          </div>
          <InstrumentCard
            instrument={previewInstrumentQuery.data}
            quote={previewQuoteQuery.data}
            sparkline={sparkline}
            locale={locale}
            size="sm"
            active={selected.includes(previewInstrumentQuery.data.symbol)}
            onClick={() => toggle(previewInstrumentQuery.data!.symbol)}
          />
          <div className="mt-2 flex justify-end">
            <Button
              size="sm"
              variant={selected.includes(previewInstrumentQuery.data.symbol) ? "secondary" : "default"}
              onClick={() => toggle(previewInstrumentQuery.data!.symbol)}
            >
              {selected.includes(previewInstrumentQuery.data.symbol) ? (
                <>
                  <X className="size-3.5" />
                  {t("account.removeFromPortfolio")}
                </>
              ) : (
                <>
                  <Plus className="size-3.5" />
                  {t("account.addToPortfolio")}
                </>
              )}
            </Button>
          </div>
        </div>
      )}

      {selected.length > 0 && (
        <div className="flex flex-col gap-2">
          <span className="text-xs font-medium text-muted-foreground">
            {t("account.selectedSymbols", { count: selected.length, max })}
          </span>
          <div className="flex flex-wrap gap-2">
            {selectedInstruments.map((inst) => (
              <button
                key={inst.symbol}
                type="button"
                onClick={() => setPreviewSymbol(inst.symbol)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors",
                  preview === inst.symbol
                    ? "border-primary bg-primary/10 text-primary"
                    : "border-border bg-secondary/60 hover:bg-secondary",
                )}
              >
                <Check className="size-3 opacity-70" />
                {instrumentDisplayName(inst, locale)}
                <span className="text-muted-foreground">{inst.symbol}</span>
                <X
                  className="size-3 opacity-60 hover:opacity-100"
                  onClick={(e) => {
                    e.stopPropagation();
                    toggle(inst.symbol);
                  }}
                />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
