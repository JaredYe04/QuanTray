export type OrderSide = "buy" | "sell";
export type OrderType = "market" | "limit";
export type OrderStatus =
  | "pending"
  | "submitted"
  | "partial"
  | "filled"
  | "cancelled"
  | "rejected";

export interface Bar {
  timestamp: string;
  symbol: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface Tick {
  timestamp: string;
  symbol: string;
  last_price: number;
  bid_price: number;
  ask_price: number;
  last_volume: number;
  bid_size?: number;
  ask_size?: number;
}

export interface OrderRequest {
  symbol: string;
  side: OrderSide;
  type?: OrderType;
  volume: number;
  price?: number;
  client_order_id?: string;
}

export interface Order {
  order_id: string;
  symbol: string;
  side: OrderSide;
  type: OrderType;
  price?: number;
  volume: number;
  filled_volume: number;
  status: OrderStatus;
  timestamp: string;
  exchange_id?: string;
  client_order_id?: string;
}

export interface Trade {
  trade_id: string;
  order_id: string;
  symbol: string;
  side: OrderSide;
  price: number;
  volume: number;
  commission: number;
  timestamp: string;
}

export interface Position {
  symbol: string;
  volume: number;
  avg_price: number;
  pnl: number;
  realized_pnl: number;
  updated_at: string;
}

export interface AccountInfo {
  cash_balance: number;
  total_asset: number;
  positions: Position[];
  timestamp: string;
  account_id?: number;
  account_name?: string;
  daily_pnl?: number;
  daily_pnl_pct?: number;
  prev_daily_pnl?: number;
  prev_daily_pnl_pct?: number;
  initial_cash?: number;
  total_return_pct?: number;
  annual_return_pct?: number;
}

export interface SimulatedAccountSummary {
  id: number;
  name: string;
  initial_cash: number;
  cash_balance: number;
  total_asset: number;
  strategy_name: string;
  seed_mode: string;
  seed_symbol: string;
  created_at: string;
  updated_at: string;
  is_active: boolean;
}

export interface SimulatedAccountCreate {
  name: string;
  mode?: "blank" | "backtest";
  initial_cash?: number;
  strategy_name?: string;
  strategy_params?: Record<string, unknown>;
  seed_symbol?: string;
  seed_symbols?: string[];
  seed_preset?: "1w" | "1m" | "1q" | "6m" | "1y";
}

export interface BacktestConfig {
  symbol: string;
  start: string;
  end: string;
  initial_cash?: number;
  commission_rate?: number;
  slippage_rate?: number;
  interval?: string;
  mode?: string;
  strategy_name?: string;
  strategy_params?: Record<string, unknown>;
}

export interface PerformanceMetrics {
  total_return: number;
  annual_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  total_trades: number;
  profit_factor?: number;
}

export interface BacktestResult {
  config: BacktestConfig;
  metrics: PerformanceMetrics;
  equity_curve: Array<{ timestamp: string; equity: number }>;
  trades: Trade[];
  final_account: AccountInfo;
}

export interface AlertEvent {
  id: string;
  timestamp: string;
  level: "info" | "warning" | "critical" | string;
  category: string;
  message: string;
  details: Record<string, unknown>;
}

export interface StrategyMeta {
  name: string;
  version: string;
  description: string;
  params: Record<string, unknown>;
}

export interface AuditLogEntry {
  timestamp: string;
  source: string;
  action: string;
  details: Record<string, unknown>;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
}

export interface AppLogEntry {
  id: number;
  level: string;
  logger: string;
  message: string;
  timestamp: string;
}

export type WsMessage =
  | { type: "tick"; data: Tick }
  | { type: "order_update"; data: Order }
  | { type: "subscribed"; symbol: string }
  | { type: "unsubscribed"; symbol: string }
  | { type: "pong" }
  | { type: "error"; message: string };
