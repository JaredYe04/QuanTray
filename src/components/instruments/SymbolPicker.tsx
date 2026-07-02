import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { usePreferences } from "@/context/PreferencesContext";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils/cn";
import type { Instrument } from "@/lib/types/market";

interface SymbolPickerProps {
  value: string;
  onChange: (symbol: string, instrument?: Instrument) => void;
  className?: string;
  placeholder?: string;
  autoFocus?: boolean;
}

export function SymbolPicker({
  value,
  onChange,
  className,
  placeholder,
  autoFocus,
}: SymbolPickerProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const [query, setQuery] = useState(value);
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => setQuery(value), [value]);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (!wrapRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, []);

  const searchQuery = useQuery({
    queryKey: ["symbol-picker", query],
    queryFn: () => api.getSymbols({ search: query.trim(), limit: 16 }),
    enabled: open && query.trim().length >= 1,
  });

  const results = useMemo(() => searchQuery.data ?? [], [searchQuery.data]);

  const pick = (inst: Instrument) => {
    setQuery(inst.symbol);
    onChange(inst.symbol, inst);
    setOpen(false);
  };

  return (
    <div ref={wrapRef} className={cn("relative", className)}>
      <div className="relative">
        <Search className="pointer-events-none absolute right-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          autoFocus={autoFocus}
          value={query}
          placeholder={placeholder ?? t("search.placeholder")}
          className="pr-9"
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" && results[0]) pick(results[0]);
          }}
        />
      </div>
      {open && query.trim() && (
        <ul className="absolute z-50 mt-1 max-h-60 w-full overflow-y-auto rounded-lg border border-border bg-popover py-1 shadow-lg">
          {searchQuery.isLoading && (
            <li className="px-3 py-2 text-sm text-muted-foreground">{t("common.loading")}</li>
          )}
          {!searchQuery.isLoading && results.length === 0 && (
            <li className="px-3 py-2 text-sm text-muted-foreground">{t("search.noResults")}</li>
          )}
          {results.map((inst) => (
            <li key={inst.symbol}>
              <button
                type="button"
                className="flex w-full items-baseline gap-2 px-3 py-2 text-left text-sm hover:bg-accent"
                onClick={() => pick(inst)}
              >
                <span className="min-w-0 flex-1 truncate font-medium">
                  {instrumentDisplayName(inst, locale)}
                </span>
                <span className="shrink-0 text-xs text-muted-foreground">{inst.symbol}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
