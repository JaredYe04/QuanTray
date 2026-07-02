import { useState } from "react";
import { NavLink } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BarChart3,
  FlaskConical,
  LayoutDashboard,
  LineChart,
  ScrollText,
  Settings,
  TrendingUp,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils/cn";
import { api } from "@/lib/api";
import { AccountDialog } from "@/components/accounts/AccountDialog";

const navItems = [
  { to: "/", icon: LayoutDashboard, key: "dashboard" as const },
  { to: "/market", icon: LineChart, key: "market" as const },
  { to: "/trading", icon: TrendingUp, key: "trading" as const },
  { to: "/backtest", icon: FlaskConical, key: "backtest" as const },
  { to: "/strategies", icon: BarChart3, key: "strategies" as const },
  { to: "/monitoring", icon: Activity, key: "monitoring" as const },
  { to: "/trade-log", icon: ScrollText, key: "tradeLog" as const },
  { to: "/settings", icon: Settings, key: "settings" as const },
];

export function Sidebar() {
  const { t } = useTranslation();
  const [accountOpen, setAccountOpen] = useState(false);
  const accountsQuery = useQuery({
    queryKey: ["simulated-accounts"],
    queryFn: api.getSimulatedAccounts,
  });
  const activeAccount = accountsQuery.data?.find((a) => a.is_active);

  return (
    <>
      <aside
        className="flex h-full w-[var(--sidebar-width)] shrink-0 flex-col border-r border-border bg-card/80 backdrop-blur-sm"
        aria-label={t("nav.mainNav")}
      >
        <button
          type="button"
          onClick={() => setAccountOpen(true)}
          className="flex w-full items-center gap-3 border-b border-border px-4 py-4 text-left transition-colors hover:bg-secondary/60"
        >
          <div
            className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-primary text-base font-bold text-primary-foreground shadow-sm"
            aria-hidden
          >
            Q
          </div>
          <div className="min-w-0">
            <div className="truncate text-base font-bold tracking-tight">QuanTray</div>
            <div className="truncate text-sm text-muted-foreground">
              {activeAccount?.name ?? t("dashboard.selectAccount")}
            </div>
          </div>
        </button>

      <nav className="flex flex-1 flex-col gap-1 overflow-y-auto p-2">
        {navItems.map(({ to, icon: Icon, key }) => (
          <Button
            key={to}
            variant="ghost"
            className="h-12 w-full justify-start gap-3 px-3 text-base font-medium"
            asChild
          >
            <NavLink
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                cn(
                  "rounded-lg transition-colors",
                  isActive &&
                    "bg-primary/15 text-primary hover:bg-primary/20 hover:text-primary",
                )
              }
            >
              <Icon className="size-5 shrink-0" aria-hidden />
              <span>{t(`nav.${key}`)}</span>
            </NavLink>
          </Button>
        ))}
      </nav>

      <div className="border-t border-border px-4 py-3">
        <span className="text-xs text-muted-foreground">v0.1.0</span>
      </div>
    </aside>
    <AccountDialog open={accountOpen} onOpenChange={setAccountOpen} />
    </>
  );
}
