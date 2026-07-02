import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderPlus, Pencil, Plus, Trash2, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { instrumentDisplayName } from "@/lib/marketUtils";
import { SymbolPicker } from "@/components/instruments/SymbolPicker";
import { SortableSymbolList } from "@/components/instruments/SortableSymbolList";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils/cn";
import { usePreferences } from "@/context/PreferencesContext";

interface WatchlistPanelProps {
  activeSymbol?: string;
  onSymbolSelect?: (symbol: string) => void;
  className?: string;
}

export function WatchlistPanel({
  activeSymbol,
  onSymbolSelect,
  className,
}: WatchlistPanelProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newName, setNewName] = useState("");
  const [addSymbol, setAddSymbol] = useState("");
  const [renaming, setRenaming] = useState(false);
  const [renameValue, setRenameValue] = useState("");

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: api.getWatchlists,
  });

  const watchlists = watchlistsQuery.data ?? [];
  const activeId = selectedId ?? watchlists[0]?.id ?? null;
  const activeWatchlist = watchlists.find((w) => w.id === activeId);
  const symbols = activeWatchlist?.symbols ?? [];

  const instrumentsQuery = useQuery({
    queryKey: ["watchlist-instruments", symbols.join(",")],
    queryFn: async () => {
      const results = await Promise.all(
        symbols.map((sym) => api.getSymbol(sym).catch(() => null)),
      );
      return Object.fromEntries(
        results.filter(Boolean).map((inst) => [inst!.symbol, inst!]),
      );
    },
    enabled: symbols.length > 0,
  });

  const nameMap = useMemo(() => instrumentsQuery.data ?? {}, [instrumentsQuery.data]);

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["watchlists"] });

  const createMutation = useMutation({
    mutationFn: (name: string) => api.createWatchlist(name),
    onSuccess: (wl) => {
      setSelectedId(wl.id);
      setNewName("");
      invalidate();
    },
  });

  const renameMutation = useMutation({
    mutationFn: ({ id, name }: { id: number; name: string }) => api.renameWatchlist(id, name),
    onSuccess: () => {
      setRenaming(false);
      invalidate();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteWatchlist(id),
    onSuccess: () => {
      setSelectedId(null);
      invalidate();
    },
  });

  const addSymbolMutation = useMutation({
    mutationFn: ({ id, symbol }: { id: number; symbol: string }) =>
      api.addWatchlistSymbol(id, symbol),
    onSuccess: () => {
      setAddSymbol("");
      invalidate();
    },
  });

  const reorderMutation = useMutation({
    mutationFn: ({ id, symbols: syms }: { id: number; symbols: string[] }) =>
      api.reorderWatchlist(id, syms),
    onSuccess: invalidate,
  });

  const actionMutation = useMutation({
    mutationFn: ({
      id,
      symbol,
      action,
    }: {
      id: number;
      symbol: string;
      action: "up" | "down" | "top" | "pin" | "unpin";
    }) => api.watchlistSymbolAction(id, symbol, action),
    onSuccess: invalidate,
  });

  const listItems = symbols.map((sym) => {
    const inst = nameMap[sym];
    return {
      id: sym,
      label: inst ? instrumentDisplayName(inst, locale) : sym,
      subLabel: inst ? sym : undefined,
    };
  });

  return (
    <div className={cn("flex flex-col gap-3 rounded-xl border border-border bg-card p-4", className)}>
      <div className="flex flex-wrap items-center gap-2">
        <Select
          value={activeId != null ? String(activeId) : ""}
          onValueChange={(v) => setSelectedId(Number(v))}
        >
          <SelectTrigger className="min-w-[140px] flex-1">
            <SelectValue placeholder={t("watchlist.select")} />
          </SelectTrigger>
          <SelectContent>
            {watchlists.map((wl) => (
              <SelectItem key={wl.id} value={String(wl.id)}>
                {wl.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          variant="outline"
          size="icon"
          title={t("watchlist.create")}
          onClick={() => newName.trim() && createMutation.mutate(newName.trim())}
          disabled={!newName.trim() || createMutation.isPending}
        >
          <FolderPlus className="size-4" />
        </Button>
        {activeWatchlist && (
          <>
            <Button
              variant="outline"
              size="icon"
              title={t("watchlist.rename")}
              onClick={() => {
                setRenaming(true);
                setRenameValue(activeWatchlist.name);
              }}
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="outline"
              size="icon"
              title={t("watchlist.delete")}
              onClick={() => deleteMutation.mutate(activeWatchlist.id)}
              disabled={deleteMutation.isPending}
            >
              <Trash2 className="size-4" />
            </Button>
          </>
        )}
      </div>

      <div className="flex gap-2">
        <Input
          placeholder={t("watchlist.newListPlaceholder")}
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          className="flex-1"
        />
      </div>

      {renaming && activeWatchlist && (
        <div className="flex gap-2">
          <Input
            value={renameValue}
            onChange={(e) => setRenameValue(e.target.value)}
            className="flex-1"
          />
          <Button
            size="sm"
            onClick={() =>
              renameMutation.mutate({ id: activeWatchlist.id, name: renameValue.trim() })
            }
          >
            {t("common.save")}
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setRenaming(false)}>
            <X className="size-4" />
          </Button>
        </div>
      )}

      {activeWatchlist && (
        <>
          <div className="flex gap-2">
            <SymbolPicker
              className="flex-1"
              value={addSymbol}
              onChange={(sym) => {
                setAddSymbol(sym);
                addSymbolMutation.mutate({ id: activeWatchlist.id, symbol: sym });
              }}
              placeholder={t("watchlist.addSymbolPlaceholder")}
            />
            <Button
              size="sm"
              disabled={!addSymbol.trim() || addSymbolMutation.isPending}
              onClick={() =>
                addSymbolMutation.mutate({
                  id: activeWatchlist.id,
                  symbol: addSymbol.trim(),
                })
              }
            >
              <Plus className="size-4" />
            </Button>
          </div>

          <p className="text-[10px] text-muted-foreground">{t("instrument.contextMenuHint")}</p>

          <div className="max-h-48 overflow-y-auto">
            {symbols.length === 0 ? (
              <p className="py-4 text-center text-sm text-muted-foreground">
                {t("market.emptyWatchlist")}
              </p>
            ) : (
              <SortableSymbolList
                items={listItems}
                activeId={activeSymbol}
                onSelect={onSymbolSelect}
                onReorder={(ids) =>
                  reorderMutation.mutate({ id: activeWatchlist.id, symbols: ids })
                }
                onAction={(sym, action) =>
                  actionMutation.mutate({ id: activeWatchlist.id, symbol: sym, action })
                }
              />
            )}
          </div>
        </>
      )}
    </div>
  );
}
