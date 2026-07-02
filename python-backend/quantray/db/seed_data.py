"""Curated instrument seed data (~60 hot symbols with bilingual names)."""

from __future__ import annotations

SEED_INSTRUMENTS: list[dict] = [
    # MAG7 + mega tech
    {"symbol": "AAPL", "name_en": "Apple Inc.", "name_zh": "苹果", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech"]},
    {"symbol": "MSFT", "name_en": "Microsoft Corporation", "name_zh": "微软", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech"]},
    {"symbol": "GOOGL", "name_en": "Alphabet Inc.", "name_zh": "谷歌", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech"]},
    {"symbol": "AMZN", "name_en": "Amazon.com Inc.", "name_zh": "亚马逊", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech"]},
    {"symbol": "META", "name_en": "Meta Platforms Inc.", "name_zh": "Meta", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech"]},
    {"symbol": "NVDA", "name_en": "NVIDIA Corporation", "name_zh": "英伟达", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "tech", "ai"]},
    {"symbol": "TSLA", "name_en": "Tesla Inc.", "name_zh": "特斯拉", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "mag7", "ev"]},
    # Hot tech
    {"symbol": "AMD", "name_en": "Advanced Micro Devices", "name_zh": "AMD", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "tech", "ai"]},
    {"symbol": "AVGO", "name_en": "Broadcom Inc.", "name_zh": "博通", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "tech"]},
    {"symbol": "CRM", "name_en": "Salesforce Inc.", "name_zh": "赛富时", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "tech"]},
    {"symbol": "NFLX", "name_en": "Netflix Inc.", "name_zh": "奈飞", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "tech"]},
    {"symbol": "ORCL", "name_en": "Oracle Corporation", "name_zh": "甲骨文", "asset_class": "stock", "exchange": "NYSE", "tags": ["tech"]},
    {"symbol": "ADBE", "name_en": "Adobe Inc.", "name_zh": "Adobe", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["tech"]},
    {"symbol": "INTC", "name_en": "Intel Corporation", "name_zh": "英特尔", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["tech", "ai"]},
    {"symbol": "QCOM", "name_en": "Qualcomm Inc.", "name_zh": "高通", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["tech"]},
    {"symbol": "PLTR", "name_en": "Palantir Technologies", "name_zh": "Palantir", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "ai"]},
    {"symbol": "COIN", "name_en": "Coinbase Global", "name_zh": "Coinbase", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "crypto"]},
    # Finance
    {"symbol": "JPM", "name_en": "JPMorgan Chase", "name_zh": "摩根大通", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "finance"]},
    {"symbol": "BAC", "name_en": "Bank of America", "name_zh": "美国银行", "asset_class": "stock", "exchange": "NYSE", "tags": ["finance"]},
    {"symbol": "V", "name_en": "Visa Inc.", "name_zh": "Visa", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "finance"]},
    {"symbol": "MA", "name_en": "Mastercard Inc.", "name_zh": "万事达", "asset_class": "stock", "exchange": "NYSE", "tags": ["finance"]},
    {"symbol": "BRK-B", "name_en": "Berkshire Hathaway", "name_zh": "伯克希尔", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured"]},
    # Consumer / healthcare
    {"symbol": "WMT", "name_en": "Walmart Inc.", "name_zh": "沃尔玛", "asset_class": "stock", "exchange": "NYSE", "tags": ["consumer"]},
    {"symbol": "COST", "name_en": "Costco Wholesale", "name_zh": "好市多", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["consumer"]},
    {"symbol": "JNJ", "name_en": "Johnson & Johnson", "name_zh": "强生", "asset_class": "stock", "exchange": "NYSE", "tags": ["healthcare"]},
    {"symbol": "UNH", "name_en": "UnitedHealth Group", "name_zh": "联合健康", "asset_class": "stock", "exchange": "NYSE", "tags": ["healthcare"]},
    {"symbol": "LLY", "name_en": "Eli Lilly", "name_zh": "礼来", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "healthcare"]},
    # China ADR
    {"symbol": "BABA", "name_en": "Alibaba Group", "name_zh": "阿里巴巴", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "china"]},
    {"symbol": "PDD", "name_en": "PDD Holdings", "name_zh": "拼多多", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "china"]},
    {"symbol": "JD", "name_en": "JD.com Inc.", "name_zh": "京东", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "china"]},
    {"symbol": "BIDU", "name_en": "Baidu Inc.", "name_zh": "百度", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["china", "ai"]},
    {"symbol": "NIO", "name_en": "NIO Inc.", "name_zh": "蔚来", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "china", "ev"]},
    {"symbol": "XPEV", "name_en": "XPeng Inc.", "name_zh": "小鹏汽车", "asset_class": "stock", "exchange": "NYSE", "tags": ["china", "ev"]},
    {"symbol": "LI", "name_en": "Li Auto Inc.", "name_zh": "理想汽车", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["china", "ev"]},
    # Broad ETFs
    {"symbol": "SPY", "name_en": "SPDR S&P 500 ETF", "name_zh": "标普500 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf", "index"]},
    {"symbol": "QQQ", "name_en": "Invesco QQQ Trust", "name_zh": "纳指100 ETF", "asset_class": "etf", "exchange": "NASDAQ", "tags": ["featured", "etf", "tech"]},
    {"symbol": "DIA", "name_en": "SPDR Dow Jones ETF", "name_zh": "道指 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf"]},
    {"symbol": "IWM", "name_en": "iShares Russell 2000 ETF", "name_zh": "罗素2000 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["etf"]},
    {"symbol": "VTI", "name_en": "Vanguard Total Stock Market ETF", "name_zh": "全美股市 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["etf"]},
    {"symbol": "VOO", "name_en": "Vanguard S&P 500 ETF", "name_zh": "先锋标普500", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf"]},
    # Sector ETFs
    {"symbol": "XLF", "name_en": "Financial Select Sector SPDR", "name_zh": "金融板块 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["etf", "finance"]},
    {"symbol": "XLK", "name_en": "Technology Select Sector SPDR", "name_zh": "科技板块 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf", "tech"]},
    {"symbol": "XLE", "name_en": "Energy Select Sector SPDR", "name_zh": "能源板块 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["etf"]},
    {"symbol": "ARKK", "name_en": "ARK Innovation ETF", "name_zh": "ARK创新 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf", "ai"]},
    {"symbol": "SOXX", "name_en": "iShares Semiconductor ETF", "name_zh": "半导体 ETF", "asset_class": "etf", "exchange": "NASDAQ", "tags": ["featured", "etf", "tech"]},
    {"symbol": "GLD", "name_en": "SPDR Gold Shares", "name_zh": "黄金 ETF", "asset_class": "etf", "exchange": "NYSE", "tags": ["featured", "etf", "commodity"]},
    # Indices
    {"symbol": "^GSPC", "name_en": "S&P 500 Index", "name_zh": "标普500指数", "asset_class": "index", "exchange": "INDEX", "tags": ["featured", "index"]},
    {"symbol": "^IXIC", "name_en": "NASDAQ Composite", "name_zh": "纳斯达克综合指数", "asset_class": "index", "exchange": "INDEX", "tags": ["featured", "index"]},
    {"symbol": "^DJI", "name_en": "Dow Jones Industrial Average", "name_zh": "道琼斯指数", "asset_class": "index", "exchange": "INDEX", "tags": ["featured", "index"]},
    {"symbol": "^VIX", "name_en": "CBOE Volatility Index", "name_zh": "恐慌指数 VIX", "asset_class": "index", "exchange": "INDEX", "tags": ["featured", "index"]},
    {"symbol": "^RUT", "name_en": "Russell 2000 Index", "name_zh": "罗素2000指数", "asset_class": "index", "exchange": "INDEX", "tags": ["index"]},
    # Energy / industrial
    {"symbol": "XOM", "name_en": "Exxon Mobil", "name_zh": "埃克森美孚", "asset_class": "stock", "exchange": "NYSE", "tags": ["energy"]},
    {"symbol": "CVX", "name_en": "Chevron Corporation", "name_zh": "雪佛龙", "asset_class": "stock", "exchange": "NYSE", "tags": ["energy"]},
    {"symbol": "BA", "name_en": "Boeing Company", "name_zh": "波音", "asset_class": "stock", "exchange": "NYSE", "tags": ["industrial"]},
    {"symbol": "DIS", "name_en": "Walt Disney Company", "name_zh": "迪士尼", "asset_class": "stock", "exchange": "NYSE", "tags": ["consumer"]},
    {"symbol": "UBER", "name_en": "Uber Technologies", "name_zh": "Uber", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "tech"]},
    {"symbol": "SHOP", "name_en": "Shopify Inc.", "name_zh": "Shopify", "asset_class": "stock", "exchange": "NYSE", "tags": ["tech"]},
    {"symbol": "SMCI", "name_en": "Super Micro Computer", "name_zh": "超微电脑", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "ai"]},
    {"symbol": "ARM", "name_en": "Arm Holdings", "name_zh": "Arm", "asset_class": "stock", "exchange": "NASDAQ", "tags": ["featured", "tech", "ai"]},
    {"symbol": "TSM", "name_en": "Taiwan Semiconductor", "name_zh": "台积电", "asset_class": "stock", "exchange": "NYSE", "tags": ["featured", "tech", "ai"]},
]

DEFAULT_WATCHLIST_NAME = "默认"
DEFAULT_WATCHLIST_SYMBOLS = [
    "NVDA", "AAPL", "MSFT", "TSLA", "META", "AMZN", "GOOGL",
    "SPY", "QQQ", "BABA", "AMD", "COIN",
]
