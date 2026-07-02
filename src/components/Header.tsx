import { useQuery } from "@tanstack/react-query";
import { Wifi, WifiOff } from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils/cn";

export function Header() {
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: api.getHealth,
    refetchInterval: 30_000,
    retry: 1,
  });

  const connected = !isError && health?.status === "ok";

  return (
    <header
      className="flex h-[var(--header-height)] shrink-0 items-center justify-between border-b border-border bg-card px-4"
      role="banner"
    >
      <div className="flex min-w-0 items-center gap-2">
        <h1 className="truncate text-sm font-semibold text-foreground">
          QuanTray
        </h1>
        {health && (
          <span className="truncate text-[11px] text-muted-foreground">
            {health.service} · {health.version}
          </span>
        )}
      </div>

      <div
        role="status"
        aria-live="polite"
        className={cn(
          "inline-flex h-7 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium",
          connected
            ? "bg-[var(--success-muted)] text-[var(--success)]"
            : "bg-[var(--danger-muted)] text-[var(--danger)]",
        )}
      >
        {connected ? (
          <Wifi className="size-3.5" aria-hidden />
        ) : (
          <WifiOff className="size-3.5" aria-hidden />
        )}
        <span>{connected ? "API Connected" : "API Offline"}</span>
      </div>
    </header>
  );
}
