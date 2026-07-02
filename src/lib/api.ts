import type {
  AccountInfo,
  AlertEvent,
  AppLogEntry,
  AuditLogEntry,
  BacktestConfig,
  BacktestResult,
  Bar,
  HealthResponse,
  Order,
  OrderRequest,
  Position,
  SimulatedAccountCreate,
  SimulatedAccountSummary,
  StrategyMeta,
  Trade,
} from "./types";
import type {
  DataSyncRequest,
  DataSyncResponse,
  EquitySnapshot,
  Instrument,
  InstrumentUpdateRequest,
  Quote,
  Watchlist,
} from "./types/market";

const API_BASE = "http://127.0.0.1:8765/api/v1";

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // ignore parse errors
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health"),

  getAccount: () => request<AccountInfo>("/account"),

  getPositions: () => request<Position[]>("/positions"),

  getHistory: (params: {
    symbol: string;
    interval?: string;
    start?: string;
    end?: string;
    refresh?: boolean;
  }) => {
    const query = new URLSearchParams();
    query.set("symbol", params.symbol);
    if (params.interval) query.set("interval", params.interval);
    if (params.start) query.set("start", params.start);
    if (params.end) query.set("end", params.end);
    if (params.refresh) query.set("refresh", "true");
    return request<Bar[]>(`/history?${query.toString()}`);
  },

  createOrder: (order: OrderRequest) =>
    request<Order>("/order", {
      method: "POST",
      body: JSON.stringify(order),
    }),

  getOrder: (orderId: string) => request<Order>(`/order/${orderId}`),

  cancelOrder: (orderId: string) =>
    request<Order>(`/order/${orderId}`, { method: "DELETE" }),

  getTrades: (params?: { start?: string; end?: string; limit?: number }) => {
    const query = new URLSearchParams();
    if (params?.start) query.set("start", params.start);
    if (params?.end) query.set("end", params.end);
    if (params?.limit) query.set("limit", String(params.limit));
    const qs = query.toString();
    return request<Trade[]>(`/trades${qs ? `?${qs}` : ""}`);
  },

  getAppLogs: (params?: {
    level?: string;
    start?: string;
    end?: string;
    limit?: number;
  }) => {
    const query = new URLSearchParams();
    if (params?.level) query.set("level", params.level);
    if (params?.start) query.set("start", params.start);
    if (params?.end) query.set("end", params.end);
    if (params?.limit) query.set("limit", String(params.limit));
    const qs = query.toString();
    return request<AppLogEntry[]>(`/logs${qs ? `?${qs}` : ""}`);
  },

  exportAppLogs: async (params?: { level?: string; start?: string; end?: string }) => {
    const query = new URLSearchParams();
    if (params?.level) query.set("level", params.level);
    if (params?.start) query.set("start", params.start);
    if (params?.end) query.set("end", params.end);
    const qs = query.toString();
    const response = await fetch(`${API_BASE}/logs/export${qs ? `?${qs}` : ""}`);
    if (!response.ok) throw new ApiError(response.statusText, response.status);
    return response.text();
  },

  getStrategies: () => request<StrategyMeta[]>("/strategies"),

  runBacktest: (config: BacktestConfig) =>
    request<BacktestResult>("/backtest", {
      method: "POST",
      body: JSON.stringify(config),
    }),

  getAlerts: () => request<AlertEvent[]>("/alerts"),

  getAudit: () => request<AuditLogEntry[]>("/audit"),

  getSymbols: (params?: {
    search?: string;
    asset_class?: string;
    featured?: boolean;
    tag?: string;
    limit?: number;
  }) => {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.asset_class) query.set("asset_class", params.asset_class);
    if (params?.featured) query.set("featured", "true");
    if (params?.tag) query.set("tag", params.tag);
    if (params?.limit) query.set("limit", String(params.limit));
    const qs = query.toString();
    return request<Instrument[]>(`/symbols${qs ? `?${qs}` : ""}`);
  },

  getSymbol: (symbol: string) =>
    request<Instrument>(`/symbols/${encodeURIComponent(symbol)}`),

  updateInstrument: (symbol: string, body: InstrumentUpdateRequest) =>
    request<Instrument>(`/instruments/${encodeURIComponent(symbol)}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  getQuote: (symbol: string) =>
    request<Quote>(`/quote?symbol=${encodeURIComponent(symbol)}`),

  syncData: (body: DataSyncRequest) =>
    request<DataSyncResponse>("/data/sync", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getWatchlists: () => request<Watchlist[]>("/watchlists"),

  createWatchlist: (name: string) =>
    request<Watchlist>("/watchlists", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),

  renameWatchlist: (watchlistId: number, name: string) =>
    request<Watchlist>(`/watchlists/${watchlistId}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),

  deleteWatchlist: (watchlistId: number) =>
    request<void>(`/watchlists/${watchlistId}`, { method: "DELETE" }),

  addWatchlistSymbol: (watchlistId: number, symbol: string) =>
    request<Watchlist>(`/watchlists/${watchlistId}/symbols`, {
      method: "POST",
      body: JSON.stringify({ symbol }),
    }),

  removeWatchlistSymbol: (watchlistId: number, symbol: string) =>
    request<void>(`/watchlists/${watchlistId}/symbols/${encodeURIComponent(symbol)}`, {
      method: "DELETE",
    }),

  reorderWatchlist: (watchlistId: number, symbols: string[]) =>
    request<Watchlist>(`/watchlists/${watchlistId}/symbols/order`, {
      method: "PUT",
      body: JSON.stringify({ symbols }),
    }),

  watchlistSymbolAction: (
    watchlistId: number,
    symbol: string,
    action: "up" | "down" | "top" | "pin" | "unpin",
  ) =>
    request<Watchlist>(`/watchlists/${watchlistId}/symbols/action`, {
      method: "POST",
      body: JSON.stringify({ symbol, action }),
    }),

  getFeaturedOrder: () => request<string[]>("/layout/featured"),

  setFeaturedOrder: (symbols: string[]) =>
    request<string[]>("/layout/featured", {
      method: "PUT",
      body: JSON.stringify({ symbols }),
    }),

  getEquityHistory: (params?: { start?: string; end?: string }) => {
    const query = new URLSearchParams();
    if (params?.start) query.set("start", params.start);
    if (params?.end) query.set("end", params.end);
    const qs = query.toString();
    return request<EquitySnapshot[]>(`/account/equity-history${qs ? `?${qs}` : ""}`);
  },

  getSimulatedAccounts: () => request<SimulatedAccountSummary[]>("/simulated-accounts"),

  createSimulatedAccount: (body: SimulatedAccountCreate) =>
    request<SimulatedAccountSummary>("/simulated-accounts", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  activateSimulatedAccount: (id: number) =>
    request<SimulatedAccountSummary>(`/simulated-accounts/${id}/activate`, {
      method: "POST",
    }),

  renameSimulatedAccount: (id: number, name: string) =>
    request<SimulatedAccountSummary>(`/simulated-accounts/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),

  updateSimulatedAccount: (
    id: number,
    body: { name?: string; strategy_name?: string; strategy_params?: Record<string, unknown> },
  ) =>
    request<SimulatedAccountSummary>(`/simulated-accounts/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  refreshLive: () =>
    request<{
      ok: boolean;
      strategy?: string | null;
      orders?: Array<{ order_id: string; symbol: string; side: string }>;
      synced?: Array<{ symbol: string; bars_synced: number }>;
    }>("/live/refresh", { method: "POST" }),

  getLiveStatus: () =>
    request<{ last_run?: string | null; last_result?: Record<string, unknown> }>("/live/status"),

  deleteSimulatedAccount: (id: number) =>
    request<void>(`/simulated-accounts/${id}`, { method: "DELETE" }),

  exportSimulatedAccount: async (id: number) => {
    const response = await fetch(`${API_BASE}/simulated-accounts/${id}/export`);
    if (!response.ok) throw new ApiError(response.statusText, response.status);
    return response.text();
  },
};

export { ApiError };
