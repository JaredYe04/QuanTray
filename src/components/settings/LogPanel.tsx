import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import { usePreferences } from "@/context/PreferencesContext";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils/cn";

const LOG_LEVELS = ["ALL", "ERROR", "WARNING", "INFO", "DEBUG"] as const;

function levelClass(level: string) {
  switch (level.toUpperCase()) {
    case "ERROR":
    case "CRITICAL":
      return "text-destructive";
    case "WARNING":
      return "text-amber-600 dark:text-amber-400";
    case "INFO":
      return "text-foreground";
    default:
      return "text-muted-foreground";
  }
}

export function LogPanel() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const [level, setLevel] = useState<(typeof LOG_LEVELS)[number]>("ALL");

  const logsQuery = useQuery({
    queryKey: ["app-logs", level],
    queryFn: () =>
      api.getAppLogs({
        level: level === "ALL" ? undefined : level,
        limit: 500,
      }),
    refetchInterval: 15_000,
  });

  const handleExport = async () => {
    const text = await api.exportAppLogs(level === "ALL" ? undefined : { level });
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `quantray-logs-${new Date().toISOString().slice(0, 10)}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card>
      <CardHeader className="flex-row items-start justify-between space-y-0">
        <div>
          <CardTitle>{t("settings.logs")}</CardTitle>
          <CardDescription>{t("settings.logsDescription")}</CardDescription>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => void logsQuery.refetch()}>
            <RefreshCw className="size-4" />
            {t("settings.refreshLogs")}
          </Button>
          <Button variant="outline" size="sm" onClick={() => void handleExport()}>
            <Download className="size-4" />
            {t("settings.exportLogs")}
          </Button>
        </div>
      </CardHeader>
      <CardContent className="grid gap-4">
        <div className="flex flex-wrap items-end gap-4">
          <div className="flex flex-col gap-2">
            <Label>{t("settings.logLevel")}</Label>
            <Select value={level} onValueChange={(v) => setLevel(v as typeof level)}>
              <SelectTrigger className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {LOG_LEVELS.map((lv) => (
                  <SelectItem key={lv} value={lv}>
                    {lv}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <p className="text-xs text-muted-foreground">{t("settings.logRetention")}</p>
        </div>

        <div className="max-h-[420px] overflow-auto rounded-md border border-border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-44">{t("common.time")}</TableHead>
                <TableHead className="w-24">{t("common.level")}</TableHead>
                <TableHead className="w-36">{t("settings.logSource")}</TableHead>
                <TableHead>{t("settings.logMessage")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {logsQuery.isLoading ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center text-muted-foreground">
                    {t("common.loading")}…
                  </TableCell>
                </TableRow>
              ) : (logsQuery.data ?? []).length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center text-muted-foreground">
                    {t("settings.noLogs")}
                  </TableCell>
                </TableRow>
              ) : (
                (logsQuery.data ?? []).map((entry) => (
                  <TableRow key={entry.id}>
                    <TableCell className="whitespace-nowrap text-xs tabular-nums">
                      {formatDateTime(entry.timestamp, locale)}
                    </TableCell>
                    <TableCell className={cn("text-xs font-medium", levelClass(entry.level))}>
                      {entry.level}
                    </TableCell>
                    <TableCell className="max-w-[140px] truncate text-xs text-muted-foreground">
                      {entry.logger}
                    </TableCell>
                    <TableCell className="whitespace-pre-wrap break-all text-xs">
                      {entry.message}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  );
}
