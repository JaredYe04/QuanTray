import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { DataSourceBadge } from "@/components/market/DataSourceBadge";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { formatCurrency, formatNumber } from "@/lib/utils";
import type { Instrument, Quote } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";

interface QuoteHeaderProps {
  instrument?: Instrument | null;
  quote?: Quote | null;
  locale?: string;
  actions?: ReactNode;
}

function sessionLabel(session: string | undefined, t: (key: string) => string) {
  switch (session) {
    case "open":
      return t("market.sessionOpen");
    case "pre":
      return t("market.sessionPre");
    case "post":
      return t("market.sessionPost");
    case "closed":
      return t("market.sessionClosed");
    default:
      return t("market.sessionUnknown");
  }
}

function sessionClass(session: string | undefined) {
  switch (session) {
    case "open":
      return "border-emerald-500/40 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400";
    case "pre":
    case "post":
      return "border-amber-500/40 bg-amber-500/10 text-amber-600 dark:text-amber-400";
    case "closed":
      return "border-border bg-secondary/60 text-muted-foreground";
    default:
      return "border-border bg-secondary/40 text-muted-foreground";
  }
}

export function QuoteHeader({ instrument, quote, locale = "zh-CN", actions }: QuoteHeaderProps) {
  const { t } = useTranslation();
  const symbol = quote?.symbol ?? instrument?.symbol ?? "—";
  const name = instrument ? instrumentDisplayName(instrument, locale) : symbol;

  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-2xl font-bold">{symbol}</h3>
          {quote && <DataSourceBadge source={quote.source} />}
          {quote?.market_session && (
            <span
              className={cn(
                "rounded-full border px-2 py-0.5 text-xs font-medium",
                sessionClass(quote.market_session),
              )}
            >
              {sessionLabel(quote.market_session, t)}
            </span>
          )}
        </div>
        <p className="mt-0.5 text-sm text-muted-foreground">{name}</p>
      </div>
      <div className="flex flex-wrap items-end gap-3">
        {quote && (
          <div className="text-right">
            <div className="text-3xl font-bold tabular-nums">
              {formatCurrency(quote.last, 2, locale)}
            </div>
            <div className="mt-1 flex flex-wrap justify-end gap-3 text-sm text-muted-foreground">
              <span>
                {t("market.bidAsk")}: {formatCurrency(quote.bid, 2, locale)} /{" "}
                {formatCurrency(quote.ask, 2, locale)}
              </span>
              <span>
                {t("market.volume")}: {formatNumber(quote.volume, 0, locale)}
              </span>
            </div>
          </div>
        )}
        {actions}
      </div>
    </div>
  );
}
