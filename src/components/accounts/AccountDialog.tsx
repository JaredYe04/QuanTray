import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FolderPlus, Trash2, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { strategyDisplayName } from "@/lib/strategyI18n";
import { formatCurrency } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { CreateAccountDialog } from "@/components/accounts/CreateAccountDialog";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface AccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function AccountDialog({ open, onOpenChange }: AccountDialogProps) {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const queryClient = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [boundStrategy, setBoundStrategy] = useState("");

  const accountsQuery = useQuery({
    queryKey: ["simulated-accounts"],
    queryFn: api.getSimulatedAccounts,
    enabled: open,
  });

  const strategiesQuery = useQuery({
    queryKey: ["strategies"],
    queryFn: api.getStrategies,
    enabled: open,
  });

  const active = accountsQuery.data?.find((a) => a.is_active);

  useEffect(() => {
    if (!open) {
      setCreateOpen(false);
      setDeleteOpen(false);
    }
  }, [open]);

  useEffect(() => {
    if (active?.strategy_name) setBoundStrategy(active.strategy_name);
    else if (strategiesQuery.data?.[0]) setBoundStrategy(strategiesQuery.data[0].name);
  }, [active?.id, active?.strategy_name, strategiesQuery.data]);

  const invalidateAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["simulated-accounts"] });
    void queryClient.invalidateQueries({ queryKey: ["account"] });
    void queryClient.invalidateQueries({ queryKey: ["equity-history"] });
    void queryClient.invalidateQueries({ queryKey: ["trades"] });
    void queryClient.invalidateQueries({ queryKey: ["positions"] });
  };

  const activateMutation = useMutation({
    mutationFn: api.activateSimulatedAccount,
    onSuccess: invalidateAll,
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteSimulatedAccount,
    onSuccess: () => {
      setDeleteOpen(false);
      invalidateAll();
    },
  });

  const bindStrategyMutation = useMutation({
    mutationFn: () => {
      if (!active) throw new Error("No active account");
      return api.updateSimulatedAccount(active.id, {
        strategy_name: boundStrategy || "",
      });
    },
    onSuccess: invalidateAll,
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

  if (!open) return null;

  return (
    <>
      <div className="fixed inset-0 z-[200] flex items-center justify-center bg-black/50 p-4">
        <div
          role="dialog"
          aria-modal
          className="relative max-h-[92vh] w-full max-w-md overflow-y-auto rounded-xl border border-border bg-card p-5 shadow-xl"
        >
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">{t("dashboard.accounts")}</h2>
              {active && (
                <p className="text-xs text-muted-foreground">
                  {active.name} · {formatCurrency(active.total_asset, 2, locale)}
                </p>
              )}
            </div>
            <Button variant="ghost" size="icon" onClick={() => onOpenChange(false)}>
              <X className="size-4" />
            </Button>
          </div>

          <div className="flex flex-col gap-3">
            <Select
              value={active ? String(active.id) : ""}
              onValueChange={(v) => activateMutation.mutate(Number(v))}
            >
              <SelectTrigger>
                <SelectValue placeholder={t("dashboard.selectAccount")} />
              </SelectTrigger>
              <SelectContent className="z-[350]">
                {(accountsQuery.data ?? []).map((acct) => (
                  <SelectItem key={acct.id} value={String(acct.id)}>
                    {acct.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className="rounded-lg border border-border bg-secondary/20 p-3">
              <Label className="text-xs text-muted-foreground">{t("account.boundStrategy")}</Label>
              <div className="mt-2 flex gap-2">
                <Select
                  value={boundStrategy || "__none__"}
                  onValueChange={(v) => setBoundStrategy(v === "__none__" ? "" : v)}
                >
                  <SelectTrigger className="flex-1">
                    <SelectValue placeholder={t("account.noStrategy")} />
                  </SelectTrigger>
                  <SelectContent className="z-[350]">
                    <SelectItem value="__none__">{t("account.manualOnly")}</SelectItem>
                    {(strategiesQuery.data ?? []).map((s) => (
                      <SelectItem key={s.name} value={s.name}>
                        {strategyDisplayName(s.name, t)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={!active || bindStrategyMutation.isPending}
                  onClick={() => bindStrategyMutation.mutate()}
                >
                  {t("common.save")}
                </Button>
              </div>
              <p className="mt-2 text-[10px] text-muted-foreground">{t("account.strategyAutoHint")}</p>
            </div>

            <div className="flex gap-2">
              <Button variant="outline" className="flex-1" onClick={() => setCreateOpen(true)}>
                <FolderPlus className="size-4" />
                {t("dashboard.newAccount")}
              </Button>
              {active && (
                <>
                  <Button variant="outline" size="icon" onClick={() => void handleExport(active.id)}>
                    <Download className="size-4" />
                  </Button>
                  <Button
                    variant="outline"
                    size="icon"
                    disabled={(accountsQuery.data?.length ?? 0) <= 1}
                    onClick={() => setDeleteOpen(true)}
                  >
                    <Trash2 className="size-4" />
                  </Button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      <CreateAccountDialog
        open={createOpen}
        onOpenChange={setCreateOpen}
        onCreated={() => invalidateAll()}
      />

      {active && (
        <ConfirmDialog
          open={deleteOpen}
          onOpenChange={setDeleteOpen}
          title={t("account.deleteConfirmTitle")}
          description={t("account.deleteConfirmDesc", { name: active.name })}
          confirmLabel={t("dashboard.deleteAccount")}
          destructive
          loading={deleteMutation.isPending}
          onConfirm={() => deleteMutation.mutate(active.id)}
        />
      )}
    </>
  );
}
