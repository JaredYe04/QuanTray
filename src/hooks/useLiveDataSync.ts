import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";

const REFRESH_MS = 60_000;

/** Sync latest market data and run bound strategy on app open + interval. */
export function useLiveDataSync() {
  const queryClient = useQueryClient();

  useEffect(() => {
    let cancelled = false;

    const refresh = async () => {
      try {
        await api.refreshLive();
        if (cancelled) return;
        await Promise.all([
          queryClient.invalidateQueries({ queryKey: ["history"] }),
          queryClient.invalidateQueries({ queryKey: ["quote"] }),
          queryClient.invalidateQueries({ queryKey: ["account"] }),
          queryClient.invalidateQueries({ queryKey: ["positions"] }),
          queryClient.invalidateQueries({ queryKey: ["trades"] }),
          queryClient.invalidateQueries({ queryKey: ["equity-history"] }),
        ]);
      } catch {
        // Backend may still be starting
      }
    };

    void refresh();
    const timer = window.setInterval(() => void refresh(), REFRESH_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [queryClient]);
}
