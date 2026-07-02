import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { useSyncProgress } from "@/context/SyncProgressContext";
import { syncSymbolData } from "@/lib/syncWithProgress";
import { strategyDisplayName } from "@/lib/strategyI18n";
import { formatCurrency } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { PortfolioSymbolPicker } from "@/components/accounts/PortfolioSymbolPicker";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils/cn";
import type { SimulatedAccountSummary } from "@/lib/types";

const CASH_PRESETS = [1_000, 10_000, 100_000, 1_000_000] as const;
const TIME_PRESETS = ["1w", "1m", "1q", "6m", "1y"] as const;
const PRESET_LABELS: Record<(typeof TIME_PRESETS)[number], string> = {
  "1w": "dashboard.preset1w",
  "1m": "dashboard.preset1m",
  "1q": "dashboard.preset1q",
  "6m": "dashboard.preset6m",
  "1y": "dashboard.preset1y",
};

interface CreateAccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated?: (account: SimulatedAccountSummary) => void;
}

export function CreateAccountDialog({ open, onOpenChange, onCreated }: CreateAccountDialogProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const { startSync, updateProgress, updateDetail, finishSync } = useSyncProgress();
  const [name, setName] = useState("");
  const [mode, setMode] = useState<"blank" | "backtest">("blank");
  const [initialCash, setInitialCash] = useState(100_000);
  const [strategy, setStrategy] = useState("double_ma");
  const [seedSymbols, setSeedSymbols] = useState<string[]>(["SPY"]);
  const [seedPreset, setSeedPreset] = useState<(typeof TIME_PRESETS)[number]>("1m");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const strategiesQuery = useQuery({
    queryKey: ["strategies"],
    queryFn: api.getStrategies,
    enabled: open,
  });

  const resetForm = () => {
    setName("");
    setMode("blank");
    setInitialCash(100_000);
    setStrategy("double_ma");
    setSeedSymbols(["SPY"]);
    setSeedPreset("1m");
    setError(null);
  };

  const handleClose = () => {
    if (submitting) return;
    resetForm();
    onOpenChange(false);
  };

  const invalidateAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["simulated-accounts"] });
    void queryClient.invalidateQueries({ queryKey: ["account"] });
    void queryClient.invalidateQueries({ queryKey: ["equity-history"] });
    void queryClient.invalidateQueries({ queryKey: ["trades"] });
    void queryClient.invalidateQueries({ queryKey: ["positions"] });
  };

  const handleCreate = async () => {
    if (!name.trim()) return;
    setSubmitting(true);
    setError(null);
    const taskId = startSync(t("account.creating"));
    try {
      const symbols = mode === "backtest" ? seedSymbols : [];
      const syncShare = mode === "backtest" ? 55 : 0;
      const backtestShare = mode === "backtest" ? 35 : 0;
      const saveShare = 100 - syncShare - backtestShare;

      if (mode === "backtest") {
        for (let i = 0; i < symbols.length; i++) {
          const sym = symbols[i];
          const slice = syncShare / symbols.length;
          const base = i * slice;
          updateDetail(taskId, t("sync.stepFetch", { symbol: sym, current: i + 1, total: symbols.length }));
          updateProgress(taskId, base + 2);
          await syncSymbolData(
            sym,
            "1d",
            true,
            (pct) => updateProgress(taskId, base + (pct / 100) * slice),
            undefined,
            (detail) => updateDetail(taskId, detail),
          );
        }

        updateDetail(taskId, t("account.stepBacktest"));
        updateProgress(taskId, syncShare + 5);
      } else {
        updateDetail(taskId, t("account.stepPrepare"));
        updateProgress(taskId, 20);
      }

      updateDetail(taskId, t("account.stepSave"));
      updateProgress(taskId, syncShare + backtestShare + 5);

      const account = await api.createSimulatedAccount({
        name: name.trim(),
        mode,
        initial_cash: initialCash,
        strategy_name: strategy,
        seed_symbol: seedSymbols[0] ?? "SPY",
        seed_symbols: seedSymbols,
        seed_preset: seedPreset,
      });

      updateDetail(taskId, t("account.stepActivate"));
      updateProgress(taskId, syncShare + backtestShare + saveShare * 0.7);
      await api.activateSimulatedAccount(account.id);
      updateProgress(taskId, 100);

      invalidateAll();
      onCreated?.(account);
      resetForm();
      onOpenChange(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      finishSync(taskId);
      setSubmitting(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[400] flex items-center justify-center bg-black/60 p-4">
      <div
        role="dialog"
        aria-modal
        className={cn(
          "relative max-h-[92vh] w-full overflow-y-auto rounded-xl border border-border bg-card p-5 shadow-2xl",
          mode === "backtest" ? "max-w-3xl" : "max-w-lg",
        )}
      >
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">{t("dashboard.newAccount")}</h2>
            <p className="text-xs text-muted-foreground">{t("account.createSubtitle")}</p>
          </div>
          <Button variant="ghost" size="icon" disabled={submitting} onClick={handleClose}>
            <X className="size-4" />
          </Button>
        </div>

        <div className="grid gap-4">
          <div className="grid gap-1.5">
            <Label>{t("dashboard.accountName")}</Label>
            <Input
              value={name}
              placeholder={t("account.namePlaceholder")}
              onChange={(e) => setName(e.target.value)}
              disabled={submitting}
            />
          </div>

          <div className="grid gap-2">
            <Label>{t("dashboard.initialCash")}</Label>
            <div className="flex flex-wrap gap-2">
              {CASH_PRESETS.map((amount) => (
                <Button
                  key={amount}
                  type="button"
                  size="sm"
                  variant={initialCash === amount ? "default" : "outline"}
                  disabled={submitting}
                  onClick={() => setInitialCash(amount)}
                >
                  {formatCurrency(amount, 0, locale)}
                </Button>
              ))}
            </div>
            <Input
              type="number"
              value={initialCash}
              disabled={submitting}
              onChange={(e) => setInitialCash(Number(e.target.value))}
            />
          </div>

          <div className="flex gap-2 rounded-lg border border-border p-1">
            <Button
              size="sm"
              className="flex-1"
              variant={mode === "blank" ? "default" : "ghost"}
              disabled={submitting}
              onClick={() => setMode("blank")}
            >
              {t("dashboard.blankAccount")}
            </Button>
            <Button
              size="sm"
              className="flex-1"
              variant={mode === "backtest" ? "default" : "ghost"}
              disabled={submitting}
              onClick={() => setMode("backtest")}
            >
              {t("dashboard.backtestSeed")}
            </Button>
          </div>

          {mode === "backtest" ? (
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="grid gap-3">
                <div className="grid gap-1.5">
                  <Label>{t("backtest.strategy")}</Label>
                  <Select value={strategy} onValueChange={setStrategy} disabled={submitting}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="z-[450]">
                      {(strategiesQuery.data ?? []).map((s) => (
                        <SelectItem key={s.name} value={s.name}>
                          {strategyDisplayName(s.name, t)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-1.5">
                  <Label>{t("dashboard.seedPreset")}</Label>
                  <Select
                    value={seedPreset}
                    onValueChange={(v) => setSeedPreset(v as typeof seedPreset)}
                    disabled={submitting}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="z-[450]">
                      {TIME_PRESETS.map((p) => (
                        <SelectItem key={p} value={p}>
                          {t(PRESET_LABELS[p])}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <p className="text-xs text-muted-foreground">{t("account.portfolioHint")}</p>
              </div>
              <PortfolioSymbolPicker selected={seedSymbols} onChange={setSeedSymbols} />
            </div>
          ) : (
            <div className="grid gap-1.5">
              <Label>{t("account.boundStrategy")}</Label>
              <Select value={strategy} onValueChange={setStrategy} disabled={submitting}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="z-[450]">
                  {(strategiesQuery.data ?? []).map((s) => (
                    <SelectItem key={s.name} value={s.name}>
                      {strategyDisplayName(s.name, t)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}

          {error && <p className="text-sm text-destructive">{error}</p>}

          <div className="flex justify-end gap-2">
            <Button variant="outline" disabled={submitting} onClick={handleClose}>
              {t("common.cancel")}
            </Button>
            <Button
              disabled={
                submitting || !name.trim() || (mode === "backtest" && seedSymbols.length === 0)
              }
              onClick={() => void handleCreate()}
            >
              {submitting ? t("common.loading") : t("dashboard.newAccount")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
