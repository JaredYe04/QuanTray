import { InstrumentCard } from "./InstrumentCard";
import type { Instrument, Quote } from "@/lib/types/market";
import { cn } from "@/lib/utils/cn";

interface InstrumentGridProps {
  instruments: Instrument[];
  quotes?: Record<string, Quote | undefined>;
  sparklines?: Record<string, number[]>;
  activeSymbol?: string;
  locale?: string;
  onSelect?: (symbol: string) => void;
  className?: string;
  columns?: 2 | 3 | 4;
}

export function InstrumentGrid({
  instruments,
  quotes = {},
  sparklines = {},
  activeSymbol,
  locale = "zh-CN",
  onSelect,
  className,
  columns = 4,
}: InstrumentGridProps) {
  const gridCols = {
    2: "sm:grid-cols-2",
    3: "sm:grid-cols-2 lg:grid-cols-3",
    4: "sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4",
  };

  if (instruments.length === 0) return null;

  return (
    <div className={cn("grid gap-3", gridCols[columns], className)}>
      {instruments.map((inst) => (
        <InstrumentCard
          key={inst.symbol}
          instrument={inst}
          quote={quotes[inst.symbol]}
          sparkline={sparklines[inst.symbol]}
          active={activeSymbol === inst.symbol}
          locale={locale}
          onClick={onSelect ? () => onSelect(inst.symbol) : undefined}
        />
      ))}
    </div>
  );
}
