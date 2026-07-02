/** Market data types — see docs/INTEGRATION.md */

export type AssetClass = "stock" | "etf" | "index" | "fund";

export type BarInterval = "1m" | "5m" | "1d" | "1wk" | "1mo";

export interface Instrument {
  symbol: string;
  name: string;
  name_en: string;
  name_zh: string;
  short_name?: string;
  asset_class: AssetClass;
  exchange: string;
  currency: string;
  tags?: string[];
}

export interface Quote {
  symbol: string;
  last: number;
  bid: number;
  ask: number;
  volume: number;
  timestamp: string;
  source: string;
  market_session?: "open" | "closed" | "pre" | "post" | "unknown" | string;
}

export interface Watchlist {
  id: number;
  name: string;
  symbols: string[];
}

export interface DataSyncRequest {
  symbol: string;
  interval: BarInterval;
  start?: string;
  end?: string;
  full?: boolean;
}

export interface DataSyncResponse {
  symbol: string;
  interval: string;
  bars_synced: number;
  source: string;
}

export interface CandlePoint {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

export interface EquitySnapshot {
  timestamp: string;
  total_asset: number;
  cash_balance: number;
  unrealized_pnl: number;
}

export interface ChartOhlcv {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  changePct: number;
}

export interface ChartRangeStats {
  startTime: number;
  endTime: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  changePct: number;
  barCount: number;
}

export interface InstrumentUpdateRequest {
  name_en?: string;
  name_zh?: string;
  short_name?: string;
  tags?: string[];
}
