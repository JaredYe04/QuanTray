import { useTranslation } from "react-i18next";
import { Database } from "lucide-react";
import { cn } from "@/lib/utils/cn";

function sourceLabel(source: string, t: (key: string) => string): string {
  if (source === "alpaca") return t("market.sourceAlpaca");
  if (source === "yahoo") return t("market.sourceYahoo");
  if (source === "yfinance") return t("market.sourceYfinance");
  if (source === "demo") return t("market.sourceDemo");
  return t("market.sourceCached");
}

export function DataSourceBadge({
  source,
  className,
}: {
  source: string;
  className?: string;
}) {
  const { t } = useTranslation();
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border border-border bg-secondary/80 px-2 py-0.5 text-xs font-medium uppercase tracking-wide text-muted-foreground",
        className,
      )}
    >
      <Database className="size-3" />
      {t("market.dataSource")}: {sourceLabel(source, t)}
    </span>
  );
}
