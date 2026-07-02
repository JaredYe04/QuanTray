import { useTranslation } from "react-i18next";
import { TrendingDown, TrendingUp } from "lucide-react";
import { DataSourceBadge } from "@/components/market/DataSourceBadge";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { formatCurrency, formatPercent, pnlClass } from "@/lib/utils";
import type { Instrument, Quote } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";

interface InstrumentCardProps {
  instrument: Instrument;
  quote?: Quote | null;
  sparkline?: number[];
  active?: boolean;
  size?: "sm" | "md" | "lg";
  locale?: string;
  onClick?: () => void;
}

function MiniSparkline({ values, positive }: { values: number[]; positive: boolean }) {
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 80;
  const h = 28;
  const points = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * w;
      const y = h - ((v - min) / range) * h;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <svg width={w} height={h} className="opacity-70">
      <polyline
        fill="none"
        stroke={positive ? "var(--color-up)" : "var(--color-down)"}
        strokeWidth="1.5"
        points={points}
      />
    </svg>
  );
}

export function InstrumentCard({
  instrument,
  quote,
  sparkline = [],
  active = false,
  size = "md",
  locale = "zh-CN",
  onClick,
}: InstrumentCardProps) {
  const { t } = useTranslation();
  const displayName = instrumentDisplayName(instrument, locale);
  const subName =
    locale === "zh-CN"
      ? instrument.name_en || instrument.name
      : instrument.name_zh || instrument.name_en;
  const changePct =
    sparkline.length >= 2
      ? (sparkline[sparkline.length - 1] - sparkline[0]) / (sparkline[0] || 1)
      : 0;

  const Comp = onClick ? "button" : "div";

  return (
    <Comp
      type={onClick ? "button" : undefined}
      onClick={onClick}
      title={`${instrument.symbol} · ${displayName}${subName ? ` / ${subName}` : ""}`}
      className={cn(
        "group relative flex flex-col rounded-xl border bg-card p-4 text-left shadow-sm transition-all duration-200",
        "hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md",
        active && "border-primary bg-primary/5 ring-1 ring-primary/30",
        size === "lg" && "p-5",
        size === "sm" && "p-3",
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <div className="truncate text-lg font-bold tracking-tight">{displayName}</div>
          <div className="mt-0.5 truncate text-sm text-muted-foreground">{instrument.symbol}</div>
          {subName && subName !== displayName && (
            <div className="truncate text-xs text-muted-foreground">{subName}</div>
          )}
        </div>
        {sparkline.length > 1 && (
          <MiniSparkline values={sparkline} positive={changePct >= 0} />
        )}
      </div>

      <div className="mt-3 flex items-end justify-between gap-2">
        <div>
          {quote ? (
            <>
              <div className="text-xl font-bold tabular-nums">
                {formatCurrency(quote.last, 2, locale)}
              </div>
              <div className={cn("mt-0.5 flex items-center gap-1 text-sm tabular-nums", pnlClass(changePct))}>
                {changePct >= 0 ? (
                  <TrendingUp className="size-3.5" />
                ) : (
                  <TrendingDown className="size-3.5" />
                )}
                {formatPercent(changePct)}
              </div>
            </>
          ) : (
            <div className="text-sm text-muted-foreground">{t("instrument.noQuote")}</div>
          )}
        </div>
        <div className="flex flex-col items-end gap-1">
          <span className="rounded-md bg-secondary px-1.5 py-0.5 text-[10px] uppercase text-muted-foreground">
            {instrument.asset_class}
          </span>
          {quote && <DataSourceBadge source={quote.source} className="text-[10px]" />}
        </div>
      </div>
    </Comp>
  );
}
