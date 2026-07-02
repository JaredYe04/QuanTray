import { SymbolSearchBar } from "@/components/SymbolSearchBar";
import type { BarInterval } from "@/lib/types/market";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useTranslation } from "react-i18next";

const INTERVALS: { value: BarInterval; labelKey: string }[] = [
  { value: "1m", labelKey: "market.intervalIntraday" },
  { value: "5m", labelKey: "market.interval5m" },
  { value: "1d", labelKey: "market.intervalDaily" },
  { value: "1wk", labelKey: "market.intervalWeekly" },
  { value: "1mo", labelKey: "market.intervalMonthly" },
];

interface MarketToolbarProps {
  symbol: string;
  onSymbolChange: (symbol: string) => void;
  interval?: BarInterval;
  onIntervalChange?: (interval: BarInterval) => void;
  showInterval?: boolean;
  onSynced?: () => void;
}

export function MarketToolbar({
  symbol,
  onSymbolChange,
  interval = "1d",
  onIntervalChange,
  showInterval = true,
  onSynced,
}: MarketToolbarProps) {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col gap-4">
      <SymbolSearchBar
        symbol={symbol}
        onSymbolChange={onSymbolChange}
        interval={interval}
        onIntervalChange={onIntervalChange}
        showInterval={showInterval}
        onSynced={onSynced}
        fullSyncDefault
      />
      {showInterval && onIntervalChange && (
        <Tabs value={interval} onValueChange={(v) => onIntervalChange(v as BarInterval)}>
          <TabsList className="h-10">
            {INTERVALS.map(({ value, labelKey }) => (
              <TabsTrigger key={value} value={value} className="px-4 text-sm">
                {t(labelKey)}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      )}
    </div>
  );
}
