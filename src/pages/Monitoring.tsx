import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import { usePreferences } from "../context/PreferencesContext";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { Card, CardContent } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { AlertEvent, AuditLogEntry } from "../lib/types";

const selectClassName =
  "flex h-8 rounded-md border border-input bg-secondary px-2.5 py-1 text-xs text-foreground transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

export function Monitoring() {
  const { t } = useTranslation();
  const { preferences } = usePreferences();
  const locale = preferences.locale;
  const [levelFilter, setLevelFilter] = useState<string>("all");
  const [tab, setTab] = useState<"alerts" | "audit">("alerts");

  const alertsQuery = useQuery({
    queryKey: ["alerts"],
    queryFn: api.getAlerts,
    refetchInterval: 15_000,
  });

  const auditQuery = useQuery({
    queryKey: ["audit"],
    queryFn: api.getAudit,
    refetchInterval: 15_000,
    enabled: tab === "audit",
  });

  const alerts = alertsQuery.data ?? [];
  const filteredAlerts =
    levelFilter === "all" ? alerts : alerts.filter((a) => a.level === levelFilter);
  const auditEntries = (auditQuery.data ?? []).slice().reverse();

  return (
    <div className="flex flex-col gap-4 p-4">
      <div>
        <h2>{t("monitoring.title")}</h2>
        <p className="text-xs text-muted-foreground">{t("monitoring.description")}</p>
      </div>

      <Tabs value={tab} onValueChange={(v) => setTab(v as "alerts" | "audit")}>
        <TabsList>
          <TabsTrigger value="alerts">{t("monitoring.alerts")}</TabsTrigger>
          <TabsTrigger value="audit">{t("monitoring.auditLog")}</TabsTrigger>
        </TabsList>

        <TabsContent value="alerts">
          <Card>
            <CardContent className="flex flex-col gap-3 pt-3">
              <div className="flex items-center gap-2">
                <Label htmlFor="level-filter">{t("common.level")}</Label>
                <select
                  id="level-filter"
                  className={selectClassName}
                  value={levelFilter}
                  onChange={(e) => setLevelFilter(e.target.value)}
                >
                  <option value="all">{t("common.all")}</option>
                  <option value="info">{t("monitoring.info")}</option>
                  <option value="warning">{t("monitoring.warning")}</option>
                  <option value="critical">{t("monitoring.critical")}</option>
                </select>
              </div>

              {alertsQuery.isLoading ? (
                <LoadingSpinner message={t("monitoring.loadingAlerts")} />
              ) : alertsQuery.isError ? (
                <div className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                  {t("monitoring.failedAlerts")}
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("common.time")}</TableHead>
                      <TableHead>{t("common.level")}</TableHead>
                      <TableHead>{t("monitoring.category")}</TableHead>
                      <TableHead>{t("monitoring.message")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {filteredAlerts.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={4}
                          className="h-16 text-center text-muted-foreground"
                        >
                          {t("monitoring.noAlerts")}
                        </TableCell>
                      </TableRow>
                    ) : (
                      filteredAlerts.map((alert: AlertEvent) => (
                        <TableRow key={alert.id}>
                          <TableCell>{formatDateTime(alert.timestamp, locale)}</TableCell>
                          <TableCell className="uppercase">{alert.level}</TableCell>
                          <TableCell>{alert.category}</TableCell>
                          <TableCell>{alert.message}</TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="audit">
          <Card>
            <CardContent className="pt-3">
              {auditQuery.isLoading ? (
                <LoadingSpinner message={t("monitoring.loadingAudit")} />
              ) : auditQuery.isError ? (
                <div className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                  {t("monitoring.failedAudit")}
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t("common.time")}</TableHead>
                      <TableHead>{t("monitoring.source")}</TableHead>
                      <TableHead>{t("monitoring.action")}</TableHead>
                      <TableHead>{t("monitoring.details")}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {auditEntries.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={4}
                          className="h-16 text-center text-muted-foreground"
                        >
                          {t("monitoring.noAuditEntries")}
                        </TableCell>
                      </TableRow>
                    ) : (
                      auditEntries.map((entry: AuditLogEntry) => (
                        <TableRow key={`${entry.timestamp}-${entry.source}-${entry.action}`}>
                          <TableCell>{formatDateTime(entry.timestamp, locale)}</TableCell>
                          <TableCell>{entry.source}</TableCell>
                          <TableCell>{entry.action}</TableCell>
                          <TableCell className="max-w-md truncate font-mono text-[10px]">
                            {JSON.stringify(entry.details)}
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
