# QuanTray Integration Contract

Shared contract for parallel subagents. **Do not rename fields without updating this file.**

## Preferences (localStorage key: `quantray-preferences`)

```typescript
interface UserPreferences {
  schemaVersion: 1;
  locale: "zh-CN" | "en";
  fontSize: "sm" | "md" | "lg" | "xl";
  theme: "light" | "dark" | "system";
  priceColorScheme: "cn" | "us"; // cn = red up green down, us = green up red down
}
```

Defaults: `{ schemaVersion: 1, locale: "zh-CN", fontSize: "md", theme: "dark", priceColorScheme: "cn" }`

### CSS variables (frozen names)

Applied on `document.documentElement`:

| Variable | Purpose |
|----------|---------|
| `--font-size-base` | 12/14/16/18px by fontSize |
| `--color-up` | Bull / positive price |
| `--color-down` | Bear / negative price |
| `--color-up-muted` | Background tint for up |
| `--color-down-muted` | Background tint for down |
| `--bg-primary`, `--bg-secondary`, `--bg-tertiary` | Surfaces |
| `--text-primary`, `--text-secondary`, `--text-muted` | Text |
| `--border`, `--accent` | Borders & accent |

Theme via `[data-theme="light"]` / `[data-theme="dark"]` on `<html>`.

### priceColorScheme mapping

- `cn`: `--color-up` = #ef4444, `--color-down` = #22c55e
- `us`: `--color-up` = #22c55e, `--color-down` = #ef4444

## REST API (base: `http://127.0.0.1:8765/api/v1`)

### Existing (unchanged paths)

- `GET /health`, `/account`, `/positions`, `/trades`, `/strategies`, `/alerts`, `/audit`
- `GET /history?symbol=&interval=&start=&end=`
- `POST /backtest`, `POST /order`, `DELETE /order/{id}`

### New endpoints

#### `GET /symbols?search=&asset_class=&featured=&tag=&limit=50`

```json
[{
  "symbol": "AAPL",
  "name": "Apple Inc.",
  "name_en": "Apple Inc.",
  "name_zh": "苹果",
  "short_name": "",
  "asset_class": "stock",
  "exchange": "NASDAQ",
  "currency": "USD",
  "tags": ["featured", "mag7"]
}]
```

`asset_class`: `stock | etf | index | fund`

#### `GET /symbols/{symbol}` — instrument detail

#### `PATCH /instruments/{symbol}` — update name_zh, name_en, tags

Body: `{ "name_zh": "英伟达", "name_en": "NVIDIA Corporation", "tags": ["featured"] }`

#### `GET /quote?symbol=AAPL`

```json
{ "symbol": "AAPL", "last": 172.5, "bid": 172.4, "ask": 172.6, "volume": 1234567, "timestamp": "2026-07-02T10:00:00", "source": "alpaca" }
```

#### `POST /data/sync`

Body: `{ "symbol": "AAPL", "interval": "1d", "start": "...", "end": "...", "full": true }`

`full: true` triggers chunked full-history sync for daily+ intervals.

Response: `{ "symbol": "AAPL", "interval": "1d", "bars_synced": 120, "source": "yahoo" }`

#### `GET /history?symbol=&interval=&start=&end=&refresh=`

`refresh=true` forces re-sync for the requested range.

#### `GET /account/equity-history?start=&end=`

```json
[{ "timestamp": "...", "total_asset": 100000, "cash_balance": 95000, "unrealized_pnl": 1200 }]
```

#### Watchlists

- `GET /watchlists` → `[{ "id": 1, "name": "默认", "symbols": ["AAPL", "MSFT"] }]`
- `POST /watchlists` body: `{ "name": "..." }`
- `PATCH /watchlists/{id}` body: `{ "name": "..." }`
- `DELETE /watchlists/{id}`
- `POST /watchlists/{id}/symbols` body: `{ "symbol": "AAPL" }`
- `DELETE /watchlists/{id}/symbols/{symbol}`

### Intervals

`1m | 5m | 1d | 1wk | 1mo`

### WebSocket `/ws`

Client → `{ "action": "subscribe", "symbol": "AAPL" }`

Server → `{ "type": "tick", "data": Tick }` | `{ "type": "quote", "data": Quote }`

## SQLite schema

DB path: `{QUANTRAY_DATA_DIR}/quantray.db`

| Table | Key columns |
|-------|---------------|
| `instruments` | symbol PK, name, name_en, name_zh, short_name, asset_class, exchange, currency, tags JSON, source_meta JSON |
| `bars` | (symbol, interval, timestamp) PK, open, high, low, close, volume, source |
| `quotes` | symbol, timestamp, last, bid, ask, volume |
| `sync_cursors` | (symbol, interval) PK, last_sync_at, earliest_ts, latest_ts, bar_count, source, status |
| `account_snapshots` | timestamp, total_asset, cash_balance, unrealized_pnl |
| `watchlists` | id PK, name |
| `watchlist_items` | (watchlist_id, symbol) PK |

Python `Bar` model maps 1:1 to `bars` row.

## Chart component props

### `CandlestickChart`

```typescript
interface CandlestickChartProps {
  data: Array<{ time: number; open: number; high: number; low: number; close: number; volume?: number }>;
  height?: number;
  upColor?: string;
  downColor?: string;
  theme?: "light" | "dark";
}
```

`time` = Unix seconds (UTC).

### `IntradayChart`

Same as CandlestickChart but line mode for 1m intraday.

## Data source priority

| Scenario | Primary | Fallback |
|----------|---------|----------|
| Real-time quote | Alpaca | Last bar close from DB |
| History 1d/1wk/1mo | DB cache | Alpaca bars | yfinance |
| History 1m/5m | Alpaca | yfinance (7d limit) |

## File ownership (Wave 1)

| Agent | Owns |
|-------|------|
| SA-1 | package.json, tauri.conf.json, lib.rs, CI, README dev |
| SA-2 | src/locales/*, PreferencesContext, Settings appearance, tokens.css vars |
| SA-3 | python-backend/quantray/db/*, data/sync.py, alpaca_data.py, new routes |
| SA-4 | Tailwind, shadcn ui/*, DESIGN.md, Sidebar/Header layout |

Shared (main agent merges): main.tsx, App.tsx, api/deps.py, api/server.py, api.ts
