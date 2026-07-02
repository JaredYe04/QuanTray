import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FolderPlus, Trash2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { strategyDisplayName } from "@/lib/strategyI18n";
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

const PRESETS = ["1w", "1m", "1q", "6m", "1y"] as const;

export function AccountManagerPanel() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [mode, setMode] = useState<"blank" | "backtest">("blank");
  const [initialCash, setInitialCash] = useState(100_000);
  const [strategy, setStrategy] = useState("double_ma");
  const [seedSymbol, setSeedSymbol] = useState("SPY");
  const [seedPreset, setSeedPreset] = useState<(typeof PRESETS)[number]>("1m");

  const accountsQuery = useQuery({
    queryKey: ["simulated-accounts"],
    queryFn: api.getSimulatedAccounts,
  });

  const strategiesQuery = useQuery({
    queryKey: ["strategies"],
    queryFn: api.getStrategies,
    enabled: showCreate && mode === "backtest",
  });

  const active = accountsQuery.data?.find((a) => a.is_active);

  const activateMutation = useMutation({
    mutationFn: api.activateSimulatedAccount,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["simulated-accounts"] });
      void queryClient.invalidateQueries({ queryKey: ["account"] });
      void queryClient.invalidateQueries({ queryKey: ["equity-history"] });
      void queryClient.invalidateQueries({ queryKey: ["trades"] });
      void queryClient.invalidateQueries({ queryKey: ["positions"] });
    },
  });

  const createMutation = useMutation({
    mutationFn: api.createSimulatedAccount,
    onSuccess: () => {
      setShowCreate(false);
      setName("");
      void queryClient.invalidateQueries({ queryKey: ["simulated-accounts"] });
      void queryClient.invalidateQueries({ queryKey: ["account"] });
      void queryClient.invalidateQueries({ queryKey: ["equity-history"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteSimulatedAccount,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["simulated-accounts"] });
      void queryClient.invalidateQueries({ queryKey: ["account"] });
    },
  });

  const handleExport = async (id: number) => {
    const csv = await api.exportSimulatedAccount(id);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `account-${id}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Select
          value={active ? String(active.id) : ""}
          onValueChange={(v) => activateMutation.mutate(Number(v))}
        >
          <SelectTrigger className="min-w-[180px] flex-1">
            <SelectValue placeholder={t("dashboard.selectAccount")} />
          </SelectTrigger>
          <SelectContent>
            {(accountsQuery.data ?? []).map((acct) => (
              <SelectItem key={acct.id} value={String(acct.id)}>
                {acct.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button size="icon" variant="outline" onClick={() => setShowCreate((v) => !v)}>
          <FolderPlus className="size-4" />
        </Button>
        {active && (
          <>
            <Button size="icon" variant="outline" onClick={() => void handleExport(active.id)}>
              <Download className="size-4" />
            </Button>
            <Button
              size="icon"
              variant="outline"
              disabled={(accountsQuery.data?.length ?? 0) <= 1 || deleteMutation.isPending}
              onClick={() => deleteMutation.mutate(active.id)}
            >
              <Trash2 className="size-4" />
            </Button>
          </>
        )}
      </div>

      {showCreate && (
        <div className="grid gap-3 rounded-lg border border-border bg-secondary/30 p-3">
          <div className="grid gap-1.5">
            <Label>{t("dashboard.accountName")}</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="grid gap-1.5">
            <Label>{t("dashboard.initialCash")}</Label>
            <Input
              type="number"
              value={initialCash}
              onChange={(e) => setInitialCash(Number(e.target.value))}
            />
          </div>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant={mode === "blank" ? "default" : "outline"}
              onClick={() => setMode("blank")}
            >
              {t("dashboard.blankAccount")}
            </Button>
            <Button
              size="sm"
              variant={mode === "backtest" ? "default" : "outline"}
              onClick={() => setMode("backtest")}
            >
              {t("dashboard.backtestSeed")}
            </Button>
          </div>
          {mode === "backtest" && (
            <>
              <div className="grid gap-1.5">
                <Label>{t("backtest.strategy")}</Label>
                <Select value={strategy} onValueChange={setStrategy}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {(strategiesQuery.data ?? []).map((s) => (
                      <SelectItem key={s.name} value={s.name}>
                        {strategyDisplayName(s.name, t)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid gap-1.5">
                <Label>{t("common.symbol")}</Label>
                <Input value={seedSymbol} onChange={(e) => setSeedSymbol(e.target.value.toUpperCase())} />
              </div>
              <div className="grid gap-1.5">
                <Label>{t("dashboard.seedPreset")}</Label>
                <Select value={seedPreset} onValueChange={(v) => setSeedPreset(v as typeof seedPreset)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {PRESETS.map((p) => (
                      <SelectItem key={p} value={p}>
                        {t(`dashboard.preset${p}` as "dashboard.preset1w")}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </>
          )}
          <Button
            disabled={!name.trim() || createMutation.isPending}
            onClick={() =>
              createMutation.mutate({
                name: name.trim(),
                mode,
                initial_cash: initialCash,
                strategy_name: strategy,
                seed_symbol: seedSymbol,
                seed_preset: seedPreset,
              })
            }
          >
            {t("dashboard.newAccount")}
          </Button>
        </div>
      )}
    </div>
  );
}
