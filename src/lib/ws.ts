import { useCallback, useEffect, useRef, useState } from "react";
import type { Order, Tick, WsMessage } from "./types";

const WS_URL = "ws://127.0.0.1:8765/ws";

export interface UseMarketWsOptions {
  symbol?: string;
  enabled?: boolean;
  onTick?: (tick: Tick) => void;
  onOrderUpdate?: (order: Order) => void;
}

export interface UseMarketWsResult {
  connected: boolean;
  lastTick: Tick | null;
  ticks: Tick[];
  error: string | null;
  subscribe: (symbol: string) => void;
  unsubscribe: (symbol: string) => void;
}

export function useMarketWs(options: UseMarketWsOptions = {}): UseMarketWsResult {
  const { symbol, enabled = true, onTick, onOrderUpdate } = options;
  const [connected, setConnected] = useState(false);
  const [lastTick, setLastTick] = useState<Tick | null>(null);
  const [ticks, setTicks] = useState<Tick[]>([]);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const subscriptionsRef = useRef<Set<string>>(new Set());
  const onTickRef = useRef(onTick);
  const onOrderUpdateRef = useRef(onOrderUpdate);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  onTickRef.current = onTick;
  onOrderUpdateRef.current = onOrderUpdate;

  const send = useCallback((payload: Record<string, string>) => {
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(payload));
    }
  }, []);

  const subscribe = useCallback(
    (sym: string) => {
      const upper = sym.toUpperCase();
      subscriptionsRef.current.add(upper);
      send({ action: "subscribe", symbol: upper });
    },
    [send],
  );

  const unsubscribe = useCallback(
    (sym: string) => {
      const upper = sym.toUpperCase();
      subscriptionsRef.current.delete(upper);
      send({ action: "unsubscribe", symbol: upper });
    },
    [send],
  );

  useEffect(() => {
    if (!enabled) return;

    let cancelled = false;

    const connect = () => {
      if (cancelled) return;

      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (cancelled) return;
        setConnected(true);
        setError(null);
        for (const sym of subscriptionsRef.current) {
          ws.send(JSON.stringify({ action: "subscribe", symbol: sym }));
        }
        ws.send(JSON.stringify({ action: "ping" }));
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data as string) as WsMessage;
          if (message.type === "tick") {
            setLastTick(message.data);
            setTicks((prev) => [message.data, ...prev].slice(0, 100));
            onTickRef.current?.(message.data);
          } else if (message.type === "order_update") {
            onOrderUpdateRef.current?.(message.data);
          } else if (message.type === "error") {
            setError(message.message);
          }
        } catch {
          setError("Failed to parse WebSocket message");
        }
      };

      ws.onerror = () => {
        if (!cancelled) setError("WebSocket connection error");
      };

      ws.onclose = () => {
        setConnected(false);
        wsRef.current = null;
        if (!cancelled) {
          reconnectTimerRef.current = setTimeout(connect, 3000);
        }
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [enabled]);

  useEffect(() => {
    if (!enabled || !symbol || !connected) return;
    subscribe(symbol);
    return () => unsubscribe(symbol);
  }, [symbol, enabled, connected, subscribe, unsubscribe]);

  return { connected, lastTick, ticks, error, subscribe, unsubscribe };
}
