# QuanTray

QuanTray is a quantitative trading desktop application built with **Tauri 2** (Rust shell), **React + Vite** (frontend), and **FastAPI** (Python backend). The Rust host spawns the Python API as a sidecar on startup so the UI can talk to `http://127.0.0.1:8765` without a separate manual step.

QuanTray 是一款量化交易桌面应用：Rust **Tauri 2** 壳 + **React + Vite** 前端 + **FastAPI** Python 后端。Tauri 启动时自动拉起 Python 侧车进程，前端通过 `http://127.0.0.1:8765` 访问 REST/WebSocket API。

---

## Architecture | 架构概览

```
┌─────────────────────────────────────────────────────────┐
│  Tauri Desktop App (Rust)                               │
│  ┌─────────────────┐    spawn/kill    ┌──────────────┐  │
│  │ React Frontend  │ ◄── HTTP/WS ───► │ Python API   │  │
│  │ localhost:1420  │                  │ :8765        │  │
│  └─────────────────┘                  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
         │                                      │
         └──────── app data / QUANTRAY_DATA_DIR ┘
                    └── quantray.db (SQLite)
```

| Layer | Tech | Role |
|-------|------|------|
| Shell | Rust / Tauri 2 | Window, sidecar lifecycle, `get_backend_status` / `restart_backend` |
| UI | React + TypeScript + Vite + pnpm | Trading dashboard, i18n, appearance settings |
| API | Python + FastAPI + Uvicorn | Orders, history, backtest, market data, WebSocket |
| Data | SQLite + CSV cache under `data/storage` | Instruments, bars, quotes, watchlists |

**中文简述：** Tauri 桌面壳在启动时自动拉起 Python FastAPI 后端（端口 8765），退出时关闭子进程。行情与元数据写入本地 SQLite；历史 K 线可缓存到 `data/storage`。数据目录由 `QUANTRAY_DATA_DIR` 控制。

---

## Prerequisites | 开发依赖

- **Node.js** 20+ and **pnpm** 10+ (`corepack enable` or `npm i -g pnpm`)
- **Rust** stable (`rustup`, `cargo`)
- **Python** 3.12+ (system Python for dev; embedded runtime optional for production bundles)
- **Tauri system deps** — see [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/)

---

## Quick Start (Development) | 开发模式

### 1. Install frontend dependencies | 安装前端依赖

```bash
pnpm install
```

### 2. Python backend dependencies | Python 后端依赖

```bash
cd python-backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
cd ..
```

### 3. Run Tauri dev (frontend + Python sidecar) | 一键启动

```bash
pnpm dev
```

This single command:

- Starts the **Vite** dev server (`dev:web`, port 1420)
- Launches the **Tauri** desktop window
- Spawns the **Python sidecar** (`python -m quantray` from `python-backend/`)

Tauri `setup` prefers `python-backend/.venv/` when present; otherwise it uses embedded `python-backend/runtime/` or system `python` / `python3`.

**Optional — backend only (without Tauri):**

```powershell
# Windows
.\scripts\start_backend.ps1

# macOS / Linux
./scripts/start_backend.sh
```

Health check: `http://127.0.0.1:8765/api/v1/health`

**Web-only frontend (API must already be running):**

```bash
pnpm dev:web
```

---

## Settings & Appearance | 设置与外观

Open **Settings** in the sidebar. Preferences persist in browser `localStorage` under key `quantray-preferences` (see [`docs/INTEGRATION.md`](docs/INTEGRATION.md)).

在侧边栏打开 **设置**。偏好保存在 `localStorage` 键 `quantray-preferences` 中。

| Setting | Options | Description |
|---------|---------|-------------|
| **Language** / 语言 | 简体中文 (`zh-CN`), English (`en`) | Switches UI via `react-i18next` |
| **Font size** / 字体大小 | Small / Medium / Large / XL (`sm`–`xl`) | Sets CSS `--font-size-base` (12–18px) |
| **Theme** / 主题 | Light, Dark, System | Applies `data-theme` on `<html>` |
| **Price colors** / 涨跌颜色 | CN (红涨绿跌), US (绿涨红跌) | Sets `--color-up` / `--color-down` for charts and P&amp;L |

Defaults: locale `zh-CN`, font `md`, theme `dark`, price scheme `cn`.

---

## Local Database (SQLite) | 本地数据库

The backend stores market metadata and cached bars in **SQLite**:

| Item | Value |
|------|-------|
| Default path | `{QUANTRAY_DATA_DIR}/quantray.db` |
| Override | `QUANTRAY_DATABASE_URL` (SQLAlchemy URL) |

Tables: `instruments`, `bars`, `quotes`, `sync_cursors`, `watchlists`, `watchlist_items`. On first startup the DB is created and seeded with common symbols (AAPL, SPY, ^GSPC, etc.).

默认路径为 `data/storage/quantray.db`。首次启动自动建表并写入种子标的。

---

## Alpaca API Keys | Alpaca 密钥配置

Real-time quotes and intraday bars prefer **Alpaca Market Data**. Without keys, the service falls back to yfinance and last cached bar closes.

实时行情与分钟线优先走 Alpaca；未配置时回退到 yfinance 或本地缓存收盘价。

Set environment variables before starting the backend (or add them to a `.env` file in the project root — loaded by `pydantic-settings`):

```bash
# Paper / live trading (broker adapter)
ALPACA_API_KEY=your_key_id
ALPACA_SECRET_KEY=your_secret

# Market data API (bars, snapshots, quotes)
ALPACA_API_KEY=your_key_id
ALPACA_API_SECRET=your_secret
```

Get free paper keys at [Alpaca](https://alpaca.markets/). Data API uses `https://data.alpaca.markets`.

Encrypted keystore for provider keys is planned via `QUANTRAY_MASTER_KEY` and `data/secrets.enc` (see security tests).

---

## Market Charts & Intervals | 行情图表周期

Supported bar intervals (API `interval` query / `POST /data/sync` body):

| Interval | Use case |
|----------|----------|
| `1m` | Intraday line chart (Alpaca primary; yfinance ~7d limit) |
| `5m` | Short-term intraday |
| `1d` | Daily candlesticks (default) |
| `1wk` | Weekly |
| `1mo` | Monthly |

Data source priority (see [`docs/INTEGRATION.md`](docs/INTEGRATION.md)):

| Scenario | Primary | Fallback |
|----------|---------|----------|
| Real-time quote | Alpaca | Last bar close from DB |
| History 1d / 1wk / 1mo | DB cache | Alpaca → yfinance |
| History 1m / 5m | Alpaca | yfinance |

WebSocket `/ws`: send `{ "action": "subscribe", "symbol": "AAPL" }` for tick/quote pushes.

---

## Tests | 测试

```bash
cd python-backend
pip install -r requirements.txt
pytest -v
```

CI runs **pytest**, **`pnpm run build`**, and **`cargo fmt --check` + `cargo check`** in `src-tauri/`.

---

## Embedded Python (Production Bundling) | 嵌入式 Python 打包

For Windows installers without requiring system Python:

```powershell
.\scripts\setup_embedded_python.ps1
```

This downloads the official embeddable CPython package into `python-backend/runtime/`, enables `site-packages`, and installs `requirements.txt`.

Linux/macOS helper (dev / CI):

```bash
./scripts/setup_embedded_python.sh
```

Then build the desktop app — Tauri bundles `python-backend/quantray/` and `python-backend/runtime/` as resources.

---

## Production Build | 生产构建

```bash
# Optional: embed Python first (Windows)
.\scripts\setup_embedded_python.ps1

pnpm run tauri build
```

Artifacts appear under `src-tauri/target/release/bundle/`.

---

## Docker (API only) | Docker 部署 API

```bash
cd docker
docker compose up --build
```

- API: `http://localhost:8765`
- Data volume: `quantray-data` → `/data/storage`
- Optional nginx proxy: `docker compose --profile nginx up --build` → `http://localhost:8080`

---

## Environment Variables | 环境变量

| Variable | Default | Description |
|----------|---------|-------------|
| `QUANTRAY_API_HOST` | `127.0.0.1` | Bind address |
| `QUANTRAY_API_PORT` | `8765` | Bind port |
| `QUANTRAY_DATA_DIR` | `<project>/data/storage` | Market data, SQLite DB, cache |
| `QUANTRAY_DATABASE_URL` | `sqlite:///{data_dir}/quantray.db` | Optional SQLAlchemy override |
| `QUANTRAY_MASTER_KEY` | — | Optional encryption key for secrets keystore |
| `ALPACA_API_KEY` | — | Alpaca key ID (data + broker) |
| `ALPACA_API_SECRET` / `ALPACA_SECRET_KEY` | — | Alpaca secret |

---

## Tauri Commands | Tauri 命令

| Command | Description |
|---------|-------------|
| `get_backend_status` | Returns `{ running, pid, healthOk, pythonPath, dataDir, ... }` |
| `restart_backend` | Stops and restarts the Python sidecar |

---

## API Documentation | API 文档

OpenAPI spec: [`openapi.yaml`](openapi.yaml)

Integration contract (field names frozen for parallel agents): [`docs/INTEGRATION.md`](docs/INTEGRATION.md)

Base URL: `http://127.0.0.1:8765/api/v1`

**Wave 1 endpoints:** `GET /symbols`, `GET /quote`, `POST /data/sync`, watchlist CRUD under `/watchlists`.

Interactive docs (when backend is running): `http://127.0.0.1:8765/docs`

---

## i18n Locale Keys | 国际化键说明

Translation files: [`src/locales/zh-CN.json`](src/locales/zh-CN.json), [`src/locales/en.json`](src/locales/en.json).

Add matching keys to **both** files when introducing UI strings. Namespace layout:

| Namespace | Keys | Purpose |
|-----------|------|---------|
| `nav.*` | `dashboard`, `market`, `trading`, `backtest`, `strategies`, `monitoring`, `settings` | Sidebar navigation |
| `settings.*` | `appearance`, `language`, `fontSize`, `theme`, `priceColorScheme`, `themeLight/Dark/System`, `fontSizeSm/Md/Lg/Xl`, `priceColorCn/Us`, `localeZhCN`, `localeEn` | Settings page labels |
| `header.*` | `apiConnected`, `apiOffline` | Connection status badge |
| `common.*` | `save`, `loading`, `error` | Shared actions and states |

Usage in components: `const { t } = useTranslation();` then `t("nav.market")`.

---

## Project Layout | 目录结构

```
QuanTray/
├── src/                 # React frontend
│   ├── locales/         # zh-CN.json, en.json
│   └── context/         # PreferencesContext (theme, locale, colors)
├── src-tauri/           # Tauri / Rust shell (sidecar manager)
├── python-backend/
│   ├── quantray/        # FastAPI app & trading logic
│   │   ├── db/          # SQLite models, repository, seed
│   │   └── data/        # Alpaca client, sync service
│   ├── runtime/         # Embedded Python (gitignored)
│   └── tests/
├── scripts/             # start_backend, setup_embedded_python
├── docker/              # Dockerfile & compose
├── docs/INTEGRATION.md  # Shared API/UI contract
├── data/storage/        # quantray.db, CSV cache
└── openapi.yaml
```

---

## License

See repository license file (if present).
