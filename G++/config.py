"""
config.py — Central configuration for the trading bot.
All indicator settings, instrument definitions, API credentials,
trade management parameters, and filter rules live here.
"""

import os

# =============================================================================
#  CAPITAL.COM API CREDENTIALS
# =============================================================================
API_KEY = os.environ.get("API_KEY", "wFD6JmaUYnYJNhUg")
API_IDENTIFIER = os.environ.get("API_IDENTIFIER", "feridsalamanov@gmail.com")         # Capital.com login email
API_PASSWORD = os.environ.get("API_PASSWORD", '314p15iAZe"""')                      # Capital.com login password

# Environment: "demo" or "live"
# Change to "live" when ready for real trading
ENVIRONMENT = os.environ.get("TRADING_ENVIRONMENT", "live")

# Base URLs
BASE_URLS = {
    "demo": "https://demo-api-capital.backend-capital.com",
    "live": "https://api-capital.backend-capital.com",
}

# =============================================================================
#  GENERAL SETTINGS & RISK MANAGEMENT
# =============================================================================
STARTING_CAPITAL = 120.0       # USD

# Dynamic Risk Sizing
# Sizin istəyinizə uyğun olaraq stabil lot ölçüsü:
LOT_SIZE = 8.0                 # Hər zdelka üçün sabit risk ($8.0)

# =====================================================================
#  LEVERAGE — Per market class (Capital.com hesab limitinə uyğun)
# =====================================================================
# Qeyd: Hesabınızın real leverage limitləri:
#   Forex:       30:1
#   Indices:     20:1
#   Commodities: 20:1
#   Stocks:      20:1
#   Crypto:      20:1
LEVERAGE = {
    "forex":       30,   
    "crypto":      50,   
    "indices":     30,   
    "commodities": 30,   
    "stocks":      20,   
}
BACKTEST_LEVERAGE = {
    "forex":       30,
    "crypto":      50,
    "indices":     30,
    "commodities": 30,
    "stocks":      20,
}

# Account Protection
DAILY_LOSS_LIMIT_PCT = -100.0    # Gündəlik itki limitini deaktiv edirik
WEEKLY_LOSS_LIMIT_PCT = -100.0   # Həftəlik itki limitini deaktiv edirik
DRAWDOWN_PROTECTION_PCT = -0.15 # If drawn down > 15%, lot size drops
HARD_STOP_CAPITAL = 10.0        # Balans 10-a düşsə bot tam dayanır
MAX_LOSS_PER_TRADE = 10.0        # Max $10 loss per trade (riski artırdıq)
MAX_OPEN_TRADES = 6              # Eyni anda maksimum 6 zdelka açıq ola bilər (balansı qorumaq üçün)
MAX_OPEN_TRADES_PER_CLASS = 3    # Hər bazar sinfi üzrə maksimum 3 zdelka
MAX_TRADE_DURATION_HOURS = 36    # Maksimum 36 saat aciq qala biler. Sonra ozu baglanacaq
CONSECUTIVE_LOSS_PAUSE_HOURS = 4 # Pause trading after 3 consecutive losses
HIGH_VOL_MAX_LOT = 15.0         
HIGH_VOL_INSTRUMENTS = ["SOLUSD", "XRPUSD", "XAGUSD", "DOGEUSD"]

# SMC Risk/Qazanc (RR) Parametrləri
OB_TIMEFRAME = '4h'            # Order block-ların axtarılacağı vaxt aralığı
ENTRY_TIMEFRAME = '1h'         # Giriş və təsdiq şamının axtarılacağı vaxt aralığı
MAX_WAIT_DAYS = 2              # Zdelka açıldıqdan sonra maksimum gözləmə müddəti
TP1_RR = 0.8                   # 1:0.8 Risk/Reward (Yaxın TP1)
TP2_RR = 1.5                   # 1:1.5 Risk/Reward (Yaxın TP2)
TP3_RR = 3.0                   # 1:3 Risk/Reward (Yaxın TP3)

# =============================================================================
#  LIMIT ORDER SİSTEMİ — Daha Yaxşı Giriş Qiyməti
# =============================================================================
# Məntiq: Siqnal görünəndə cari qiymətdən 0.15×ATR daha yaxşı qiymətdən
# limit order qoyur. Qiymət geri çəkiləndə doldurulur → daha az slippage.
# Əgər 2 saat ərzində dolmasa → order ləğv olur (qaçan treyd yoxdur).
#
# Vizual nümunə (LONG):
#   Cari qiymət: 1.1000
#   ATR: 0.0020 → Offset: 0.0003 (0.15×ATR)
#   Limit BUY at: 1.0997  ← 3 pip aşağıdan giriş
#   SL: 1.0980 (dəyişmir)
#   TP1/TP2: dəyişmir
#
USE_LIMIT_ORDERS = True         # True = Limit order | False = Market order (anlıq)
LIMIT_ORDER_ATR_PCT = 0.25      # 0.25×ATR offset — Siqnaldan dərhal sonra pullback gözləyir, sərfəli giriş
LIMIT_ORDER_EXPIRY_HOURS = 4    # 4 saat ərzində dolmazsa ləğv et (qiymət o səviyyəyə gəlməsi üçün kifayət qədər vaxt)

# Simvol Limitləri
# Hər bir simvol üzrə eyni anda yalnız 1 ədəd açıq trade-ə icazə verilir (win rate 40-60 qaydası)
MAX_OPEN_TRADES_PER_SYMBOL = {
}

# Scoring thresholds — SNIPER MODE
SCORE_FULL_LOT = 6              # 6/6 → full lot
SCORE_REDUCED_LOT = 5           # 5/6 → reduced lot
SCORE_MIN_TO_TRADE = {
    "forex": 6,
    "crypto": 5,      # Kripto (BTC, BNB) üçün 5/6 kifayətdir (daha çox trade)
    "indices": 6,
    "commodities": 6,
    "stocks": 6
}

# =============================================================================
#  INSTRUMENTS — 100 Bazarlıq Geniş Siyahı
# =============================================================================
INSTRUMENTS = {
    # ----- Forex (25 Symbols) — 8 aktiv -----
    "EURUSD":  {"epic": "EURUSD",  "class": "forex", "active": True},  # Aktiv — güclü trend
    "GBPUSD":  {"epic": "GBPUSD",  "class": "forex", "active": False}, # Deaktiv: Backtest PF=0.85, -$1.37
    "USDJPY":  {"epic": "USDJPY",  "class": "forex", "active": True},  # Aktiv — yüksək likvid
    "USDCHF":  {"epic": "USDCHF",  "class": "forex", "active": False},
    "AUDUSD":  {"epic": "AUDUSD",  "class": "forex", "active": False}, # Backtest: PF=0.99, -$0.13 (sınırda)
    "USDCAD":  {"epic": "USDCAD",  "class": "forex", "active": True}, # Aktiv: Backtest-də yaxşı nəticə göstərdi
    "NZDUSD":  {"epic": "NZDUSD",  "class": "forex", "active": False},
    "EURGBP":  {"epic": "EURGBP",  "class": "forex", "active": False},
    "EURJPY":  {"epic": "EURJPY",  "class": "forex", "active": False}, # Deaktiv (xüsusi zərərli olduğundan çıxarıldı)
    "GBPJPY":  {"epic": "GBPJPY",  "class": "forex", "active": False}, 
    "CADJPY":  {"epic": "CADJPY",  "class": "forex", "active": False},
    "AUDCAD":  {"epic": "AUDCAD",  "class": "forex", "active": False},
    "AUDNZD":  {"epic": "AUDNZD",  "class": "forex", "active": False},
    "GBPAUD":  {"epic": "GBPAUD",  "class": "forex", "active": False}, 
    "EURAUD":  {"epic": "EURAUD",  "class": "forex", "active": False},
    "EURCAD":  {"epic": "EURCAD",  "class": "forex", "active": False},
    "GBPCAD":  {"epic": "GBPCAD",  "class": "forex", "active": False},
    "GBPCHF":  {"epic": "GBPCHF",  "class": "forex", "active": False},
    "CHFJPY":  {"epic": "CHFJPY",  "class": "forex", "active": False},
    "NZDJPY":  {"epic": "NZDJPY",  "class": "forex", "active": False},
    "AUDJPY":  {"epic": "AUDJPY",  "class": "forex", "active": False},
    "GBPNZD":  {"epic": "GBPNZD",  "class": "forex", "active": False},
    "EURCHF":  {"epic": "EURCHF",  "class": "forex", "active": False},
    "CADCHF":  {"epic": "CADCHF",  "class": "forex", "active": False},
    "NZDCAD":  {"epic": "NZDCAD",  "class": "forex", "active": False},

    # ----- Crypto (20 Symbols) — 9 aktiv -----
    "BTCUSD":  {"epic": "BTCUSD",  "class": "crypto", "active": True},
    "ETHUSD":  {"epic": "ETHUSD",  "class": "crypto", "active": True},
    "SOLUSD":  {"epic": "SOLUSD",  "class": "crypto", "active": True},
    "XRPUSD":  {"epic": "XRPUSD",  "class": "crypto", "active": True},  # Aktiv (Backtest: +$42.84, win rate 87%)
    "BNBUSD":  {"epic": "BNBUSD",  "class": "crypto", "active": True},  # Aktiv
    "ADAUSD":  {"epic": "ADAUSD",  "class": "crypto", "active": True},  # Aktiv
    "DOGEUSD": {"epic": "DOGEUSD", "class": "crypto", "active": True},  # Aktiv (Backtest: +$47.66, win rate 85.7%)
    "AVAXUSD": {"epic": "AVAXUSD", "class": "crypto", "active": True},
    "LINKUSD": {"epic": "LINKUSD", "class": "crypto", "active": True},
    "MATICUSD":{"epic": "MATICUSD","class": "crypto", "active": False}, # Deaktiv (zərərlə bağlandı)
    "DOTUSD":  {"epic": "DOTUSD",  "class": "crypto", "active": False},
    "UNIUSD":  {"epic": "UNIUSD",  "class": "crypto", "active": False},
    "LTCUSD":  {"epic": "LTCUSD",  "class": "crypto", "active": False},
    "ATOMUSD": {"epic": "ATOMUSD", "class": "crypto", "active": False},
    "BCHUSD":  {"epic": "BCHUSD",  "class": "crypto", "active": False},
    "XLMUSD":  {"epic": "XLMUSD",  "class": "crypto", "active": False},
    "TRXUSD":  {"epic": "TRXUSD",  "class": "crypto", "active": False},
    "EOSUSD":  {"epic": "EOSUSD",  "class": "crypto", "active": False},
    "ALGOUSD": {"epic": "ALGOUSD", "class": "crypto", "active": False},
    "NEARUSD": {"epic": "NEARUSD", "class": "crypto", "active": False},

    # ----- Indices (10 Symbols) — 2 aktiv -----
    "US100":   {"epic": "US100",   "class": "indices", "active": True},
    "US500":   {"epic": "US500",   "class": "indices", "active": True},
    "US30":    {"epic": "US30",    "class": "indices", "active": False}, # Deaktiv (zərərli)
    "DE40":    {"epic": "DE40",    "class": "indices", "active": False}, 
    "UK100":   {"epic": "UK100",   "class": "indices", "active": False}, 
    "JP225":   {"epic": "JP225",   "class": "indices", "active": False},
    "AU200":   {"epic": "AU200",   "class": "indices", "active": False},
    "HK50":    {"epic": "HK50",    "class": "indices", "active": False},
    "FR40":    {"epic": "FR40",    "class": "indices", "active": False},
    "EU50":    {"epic": "EU50",    "class": "indices", "active": False},

    # ----- Commodities (10 Symbols) — 2 aktiv -----
    "XAUUSD":  {"epic": "GOLD",      "class": "commodities", "active": True},
    "XAGUSD":  {"epic": "SILVER",    "class": "commodities", "active": True},  # Aktiv
    "WTI":     {"epic": "OIL_CRUDE", "class": "commodities", "active": False}, 
    "BRENT":   {"epic": "OIL_BRENT", "class": "commodities", "active": False},
    "NATGAS":  {"epic": "NAT_GAS",   "class": "commodities", "active": False},
    "COPPER":  {"epic": "COPPER",    "class": "commodities", "active": False},
    "PLATINUM":{"epic": "PLATINUM",  "class": "commodities", "active": False},
    "PALLADIUM":{"epic": "PALLADIUM","class": "commodities", "active": False},
    "COFFEE":  {"epic": "COFFEE",    "class": "commodities", "active": False},
    "SUGAR":   {"epic": "SUGAR",     "class": "commodities", "active": False},

    # ----- Stocks (35 Symbols) — 0 aktiv -----
    "AAPL":    {"epic": "AAPL",    "class": "stocks", "active": False},
    "MSFT":    {"epic": "MSFT",    "class": "stocks", "active": False}, 
    "NVDA":    {"epic": "NVDA",    "class": "stocks", "active": False}, 
    "TSLA":    {"epic": "TSLA",    "class": "stocks", "active": False}, 
    "AMZN":    {"epic": "AMZN",    "class": "stocks", "active": False},
    "GOOG":    {"epic": "GOOG",    "class": "stocks", "active": False},
    "META":    {"epic": "META",    "class": "stocks", "active": False}, # Zərər
    "NFLX":    {"epic": "NFLX",    "class": "stocks", "active": False},
    "AMD":     {"epic": "AMD",     "class": "stocks", "active": False},
    "INTC":    {"epic": "INTC",    "class": "stocks", "active": False},
    "PYPL":    {"epic": "PYPL",    "class": "stocks", "active": False},
    "BABA":    {"epic": "BABA",    "class": "stocks", "active": False},
    "JPM":     {"epic": "JPM",     "class": "stocks", "active": False},
    "BAC":     {"epic": "BAC",     "class": "stocks", "active": False},
    "DIS":     {"epic": "DIS",     "class": "stocks", "active": False},
    "NKE":     {"epic": "NKE",     "class": "stocks", "active": False},
    "WMT":     {"epic": "WMT",     "class": "stocks", "active": False},
    "KO":      {"epic": "KO",      "class": "stocks", "active": False},
    "PEP":     {"epic": "PEP",     "class": "stocks", "active": False},
    "XOM":     {"epic": "XOM",     "class": "stocks", "active": False},
    "CVX":     {"epic": "CVX",     "class": "stocks", "active": False},
    "LLY":     {"epic": "LLY",     "class": "stocks", "active": False},
    "UNH":     {"epic": "UNH",     "class": "stocks", "active": False},
    "HD":      {"epic": "HD",      "class": "stocks", "active": False},
    "COST":    {"epic": "COST",    "class": "stocks", "active": False},
    "V":       {"epic": "V",       "class": "stocks", "active": False},
    "MA":      {"epic": "MA",      "class": "stocks", "active": False},
    "PG":      {"epic": "PG",      "class": "stocks", "active": False},
    "JNJ":     {"epic": "JNJ",     "class": "stocks", "active": False},
    "MRK":     {"epic": "MRK",     "class": "stocks", "active": False},
    "ABBV":    {"epic": "ABBV",    "class": "stocks", "active": False},
    "AVGO":    {"epic": "AVGO",    "class": "stocks", "active": False},
    "QCOM":    {"epic": "QCOM",    "class": "stocks", "active": False},
    "CRM":     {"epic": "CRM",     "class": "stocks", "active": False},
}

# =============================================================================
#  INDICATOR PARAMETERS — per market class
# =============================================================================
INDICATOR_PARAMS = {
    "forex": {
        "trend_ma_type": "EMA",
        "trend_ma_period": 200,
        "adx_period": 14,
        "adx_threshold": 18,
        "rsi_period": 14,
        "rsi_long_zone": (35, 75),
        "rsi_short_zone": (25, 65),
        "atr_period": 14,
        "macd_fast": 12,
        "macd_slow": 26,
        "macd_signal": 9,
        "stoch_period": 14,
        "stoch_smooth_k": 3,
        "stoch_smooth_d": 3,
        "cci_period": 20,
        # Indicators used for scoring (ordered)
        "scoring_indicators": [
            "trend_ma", "adx", "rsi", "macd", "stochastic", "cci", "atr_trend"
        ],
    },
    "crypto": {
        "trend_ma_type": "EMA",
        "trend_ma_period": 200,
        "adx_period": 14,
        "adx_threshold": 15,          # 18→15: kripto bazarı üçün
        "rsi_period": 14,
        "rsi_long_zone": (32, 68),
        "rsi_short_zone": (32, 68),
        "atr_period": 14,
        "supertrend_period": 7,
        "supertrend_multiplier": 2.0,
        "bb_period": 20,
        "bb_std": 2.0,
        "scoring_indicators": [
            "trend_ma", "adx", "rsi", "bollinger_bandwidth", "supertrend", "atr_trend"
        ],
    },
    "indices": {
        "trend_ma_type": "SMA",
        "trend_ma_period": 200,
        "adx_period": 14,
        "adx_threshold": 18,
        "rsi_period": 14,             # 10→14
        "rsi_long_zone": (45, 75),
        "rsi_short_zone": (25, 55),
        "atr_period": 10,
        "supertrend_period": 10,
        "supertrend_multiplier": 2.5,
        "scoring_indicators": [
            "trend_ma", "adx", "rsi", "vwap", "supertrend", "price_action", "atr_trend"
        ],
    },
    "commodities": {
        "trend_ma_type": "EMA",
        "trend_ma_period": 200,
        "adx_period": 14,
        "adx_threshold": 15,          # 20→15
        "rsi_period": 14,
        "rsi_long_zone": (35, 70),
        "rsi_short_zone": (30, 65),
        "atr_period": 14,
        "supertrend_period": 10,
        "supertrend_multiplier": 3.0,
        "bb_period": 14,              # 20→14
        "bb_std": 1.8,                # 2.0→1.8
        "mfi_period": 14,
        "scoring_indicators": [
            "trend_ma", "adx", "rsi", "bollinger", "pivot_points", "mfi", "atr_trend"
        ],
    },
    "stocks": {
        "trend_ma_type": "SMA",
        "trend_ma_period": 200,
        "adx_period": 14,
        "adx_threshold": 20,
        "rsi_period": 14,
        "rsi_long_zone": (40, 70),
        "rsi_short_zone": (30, 60),
        "atr_period": 14,
        "macd_fast": 12,
        "macd_slow": 26,
        "macd_signal": 9,
        "dpo_period": 20,
        "scoring_indicators": [
            "trend_ma", "adx", "rsi", "macd", "dpo", "institutional_volume", "atr_trend"
        ],
    },
}

# =============================================================================
#  MINIMUM ATR FILTER
#  Minimum absolute ATR required to open a trade per class or symbol
# =============================================================================
MIN_ATR_FILTER = {
    # Kripto
    "BTCUSD":   50.0,
    "ETHUSD":    2.0,
    "SOLUSD":    0.5,
    "AVAXUSD":   0.2,
    "BNBUSD":    1.0,
    "ADAUSD":    0.003,
    "LINKUSD":   0.05,
    "MATICUSD":  0.001,   # 0.005 → 0.001 (düzəldildi)
    "DOGEUSD":   0.0005,
    "XRPUSD":    0.005,
    # Əmtəə
    "XAUUSD":    0.5,
    "XAGUSD":    0.05,
    "WTI":       0.3,
    "BRENT":     0.3,
    "NATGAS":    0.05,
    "COPPER":    0.02,
    # Default sinif minimumları
    "forex":     0.0002,  # 0.0003 → 0.0002
    "crypto":    0.05,    # 0.1 → 0.05
    "indices":   3.0,     # 5.0 → 3.0
    "commodities": 0.2,
    "stocks":    0.2,
}

# SNIPER MODE — Geniş SL, Yaxın TP, Tək çıxış
SL_ATR_MULTIPLIER = 2.0         # Stop-Loss = 2.0 × ATR (bazarın dalğalanmasına dözür)
TP1_ATR_MULTIPLIER = 0.8        # TP1 = 0.8 × ATR (yaxın — 40% qazancı tez zəmanətə almaq üçün)
TP2_ATR_MULTIPLIER = 2.0        # TP2 = 2.0 × ATR (uzaq — 60% hissə üçün)
TRAILING_SL_ATR_MULTIPLIER = 0.5 # Trailing stop distance after TP1

# Limit Order Settings (Pending Orders)
USE_LIMIT_ORDERS = False
LIMIT_ORDER_ATR_PCT = 0.10  # 10% of ATR retracement for entry
LIMIT_ORDER_EXPIRY_HOURS = 3 # Cancel pending order if not filled in 3 hours
TP1_CLOSE_PCT = 0.40            # 40% of position closes at TP1 (Sənin tələbin)
TP2_CLOSE_PCT = 0.60            # 60% of position closes at TP2 (Sənin tələbin)

# Per-symbol ATR multiplier overrides (DE40/US500 daha genis SL/TP)
SYMBOL_ATR_OVERRIDES = {
    "DE40":  {"sl": 2.0, "tp1": 2.5, "tp2": 4.0},  # Wider SL for volatile index
    "US500": {"sl": 2.0, "tp1": 2.5, "tp2": 4.0},  # Wider SL for volatile index
}

# =============================================================================
#  CORRELATION MAP
#  If instrument X is open, block all instruments in its correlated list.
# =============================================================================
CORRELATION_MAP = {
    "EURUSD":  ["GBPUSD", "AUDUSD", "NZDUSD", "EURJPY"],
    "GBPUSD":  ["EURUSD", "EURGBP", "GBPJPY"],
    "USDJPY":  ["USDCHF", "USDCAD", "EURJPY", "GBPJPY", "CADJPY"],
    "USDCHF":  ["USDJPY", "USDCAD"],
    "USDCAD":  ["USDJPY", "USDCHF"],
    "AUDUSD":  ["EURUSD", "NZDUSD", "AUDCAD", "AUDNZD"],
    "NZDUSD":  ["EURUSD", "AUDUSD", "AUDNZD"],
    "EURGBP":  ["GBPUSD"],
    "EURJPY":  ["USDJPY", "EURUSD"],
    "GBPJPY":  ["USDJPY", "GBPUSD"],
    "CADJPY":  ["USDJPY", "USDCAD"],
    "AUDCAD":  ["AUDUSD", "USDCAD"],
    "AUDNZD":  ["AUDUSD", "NZDUSD"],
    "GBPAUD":  ["GBPUSD", "AUDUSD"],

    "BTCUSD":  ["ETHUSD", "SOLUSD", "BNBUSD", "LINKUSD", "DOTUSD", "LTCUSD"],
    "ETHUSD":  ["BTCUSD", "SOLUSD", "BNBUSD", "LINKUSD"],
    "SOLUSD":  ["BTCUSD", "ETHUSD"],
    "BNBUSD":  ["BTCUSD", "ETHUSD"],
    "XRPUSD":  ["ADAUSD", "DOGEUSD"],
    "ADAUSD":  ["XRPUSD", "DOGEUSD"],
    "DOGEUSD": ["XRPUSD", "ADAUSD"],
    "AVAXUSD": [],
    "LINKUSD": ["BTCUSD", "ETHUSD"],
    "MATICUSD":[],
    "DOTUSD":  ["BTCUSD"],
    "UNIUSD":  [],
    "LTCUSD":  ["BTCUSD"],
    "ATOMUSD": [],

    "XAUUSD":  ["XAGUSD"],
    "XAGUSD":  ["XAUUSD"],
    "WTI":     ["BRENT"],
    "BRENT":   ["WTI"],
    "NATGAS":  [],
    "COPPER":  [],

    "US100":   ["US500", "US30"],
    "US500":   ["US100", "US30"],
    "US30":    ["US100", "US500"],
    "DE40":    ["FR40"],
    "UK100":   [],
    "JP225":   [],
    "AU200":   [],
    "HK50":    [],
    "FR40":    ["DE40"],

    "AAPL":    [],
    "MSFT":    [],
    "NVDA":    [],
    "TSLA":    [],
    "AMZN":    [],
}

# =============================================================================
#  HOUR FILTER (UTC)
#  Backteste gore en pis saatlar bloklanir, en yaxsi saatlar qeyd edilir.
# =============================================================================
# Bu UTC saatlarinda HECH BIR bazar ucun treyd acilamaz (10:00 ve 21:00)
BLOCKED_HOURS_UTC = [10, 21]

# =============================================================================
#  MARKET CLOSED WINDOWS (UTC)
#  Capital.com-un hər bazar üçün bağlı pəncərələri.
#  Format: {"SYMBOL": [("HH:MM", "HH:MM"), ...]}
# =============================================================================
MARKET_CLOSED_WINDOWS = {
    # Capital.com hər gün 21:00-21:05 UTC arasında kriptoları bağlayır
    "BTCUSD":   [("21:00", "21:10")],
    "ETHUSD":   [("21:00", "21:10")],
    "SOLUSD":   [("21:00", "21:10")],
    "BNBUSD":   [("21:00", "21:10")],
    "ADAUSD":   [("21:00", "21:10")],
    "AVAXUSD":  [("21:00", "21:10")],
    "LINKUSD":  [("21:00", "21:10")],
    "MATICUSD": [("21:00", "21:10")],
    "XRPUSD":   [("21:00", "21:10")],
    "DOGEUSD":  [("21:00", "21:10")],
    # Forex bazarları da 21:00-21:05 UTC arasında bağlıdır
    "EURUSD":   [("21:00", "21:10")],
    "GBPUSD":   [("21:00", "21:10")],
    "USDJPY":   [("21:00", "21:10")],
    "AUDUSD":   [("21:00", "21:10")],
    "USDCAD":   [("21:00", "21:10")],
    "EURJPY":   [("21:00", "21:10")],
    "GBPJPY":   [("21:00", "21:10")],
    "GBPAUD":   [("21:00", "21:10")],
    "USDCHF":   [("21:00", "21:10")],
    "NZDUSD":   [("21:00", "21:10")],
    "EURGBP":   [("21:00", "21:10")],
    "CADJPY":   [("21:00", "21:10")],
    "AUDCAD":   [("21:00", "21:10")],
    "AUDNZD":   [("21:00", "21:10")],
    # Əmtəə bazarları
    "XAUUSD":   [("21:00", "21:10")],
    "XAGUSD":   [("21:00", "21:10")],
    "WTI":      [("21:00", "21:10")],
}

# En yaxsi WR ve PnL gosteren UTC saatlar (informasiya ucun, session filter ishlidir)
BEST_HOURS_UTC = [5, 8, 16]

# =============================================================================
#  SESSION FILTER
#  Defines which sessions each instrument is allowed to trade in.
#  Times are in UTC.
# =============================================================================
SESSIONS = {
    "london":   {"start": "08:00", "end": "16:00"},
    "new_york": {"start": "13:00", "end": "21:00"},
    "asia":     {"start": "00:00", "end": "08:00"},
    "crypto":   {"start": "00:00", "end": "23:59"},  # 24/7
}

# Map: instrument → list of allowed session names
INSTRUMENT_SESSIONS = {
    # Forex
    "EURUSD":  ["london", "new_york"],
    "GBPUSD":  ["london", "new_york"],
    "USDJPY":  ["london", "new_york", "asia"],
    "USDCHF":  ["london", "new_york"],
    "AUDUSD":  ["london", "new_york", "asia"],
    "USDCAD":  ["london", "new_york"],
    "NZDUSD":  ["london", "new_york", "asia"],
    "EURGBP":  ["london", "new_york"],
    "EURJPY":  ["london", "new_york", "asia"],
    "GBPJPY":  ["london", "new_york", "asia"],
    "CADJPY":  ["london", "new_york", "asia"],
    "AUDCAD":  ["london", "new_york", "asia"],
    "AUDNZD":  ["london", "new_york", "asia"],
    "GBPAUD":  ["london", "new_york", "asia"],

    # Crypto — 24/7
    "BTCUSD":  ["crypto"],
    "ETHUSD":  ["crypto"],
    "SOLUSD":  ["crypto"],
    "XRPUSD":  ["crypto"],
    "BNBUSD":  ["crypto"],
    "ADAUSD":  ["crypto"],
    "DOGEUSD": ["crypto"],
    "AVAXUSD": ["crypto"],
    "LINKUSD": ["crypto"],
    "MATICUSD":["crypto"],
    "DOTUSD":  ["crypto"],
    "UNIUSD":  ["crypto"],
    "LTCUSD":  ["crypto"],
    "ATOMUSD": ["crypto"],

    # Indices
    "US100":   ["london", "new_york"],
    "US500":   ["london", "new_york"],
    "US30":    ["london", "new_york"],
    "DE40":    ["london"],
    "UK100":   ["london"],
    "JP225":   ["asia", "london"],
    "AU200":   ["asia", "london"],
    "HK50":    ["asia"],
    "FR40":    ["london"],

    # Commodities
    "XAUUSD":  ["london", "new_york"],
    "XAGUSD":  ["london", "new_york"],
    "WTI":     ["new_york"],
    "BRENT":   ["london", "new_york"],
    "NATGAS":  ["new_york", "london"],
    "COPPER":  ["new_york", "london"],

    # Stocks — New York
    "AAPL":    ["new_york"],
    "MSFT":    ["new_york"],
    "NVDA":    ["new_york"],
    "TSLA":    ["new_york"],
    "AMZN":    ["new_york"],
    "META":    ["new_york"],
    "GOOG":    ["new_york"],
    "NFLX":    ["new_york"],
    "AMD":     ["new_york"],
    "INTC":    ["new_york"],
    "PYPL":    ["new_york"],
    "BABA":    ["new_york"],
    "JPM":     ["new_york"],
    "BAC":     ["new_york"],
    "DIS":     ["new_york"],
    "NKE":     ["new_york"],
    "WMT":     ["new_york"],
    "KO":      ["new_york"],
    "PEP":     ["new_york"],
    "XOM":     ["new_york"],
    "CVX":     ["new_york"],
    "LLY":     ["new_york"],
    "UNH":     ["new_york"],
    "HD":      ["new_york"],
    "COST":    ["new_york"],
    "V":       ["new_york"],
    "MA":      ["new_york"],
    "PG":      ["new_york"],
    "JNJ":     ["new_york"],
    "MRK":     ["new_york"],
    "ABBV":    ["new_york"],
    "AVGO":    ["new_york"],
    "QCOM":    ["new_york"],
    "CRM":     ["new_york"],
}

# =============================================================================
#  NEWS FILTER — ForexFactory
# =============================================================================
NEWS_WINDOW_MINUTES = 30  # ±30 minutes around high-impact events

# Map currency codes to affected instruments
CURRENCY_INSTRUMENT_MAP = {
    "USD": ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD",
            "NZDUSD", "BTCUSD", "ETHUSD", "XAUUSD", "XAGUSD", "WTI",
            "BRENT", "NATGAS", "COPPER", "US100", "US500", "US30",
            "AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "META", "GOOG",
            "SOLUSD", "XRPUSD", "DOGEUSD", "LINKUSD", "DOTUSD", "LTCUSD",
            "BNBUSD", "ADAUSD", "AVAXUSD", "MATICUSD"],
    "EUR": ["EURUSD", "EURGBP", "EURJPY", "EURAUD", "EURCAD", "DE40", "FR40"],
    "GBP": ["GBPUSD", "EURGBP", "GBPJPY", "GBPAUD", "GBPCAD", "GBPCHF", "UK100"],
    "JPY": ["USDJPY", "EURJPY", "GBPJPY", "CADJPY", "AUDJPY", "NZDJPY", "JP225"],
    "CHF": ["USDCHF", "EURCHF", "GBPCHF", "CADCHF"],
    "AUD": ["AUDUSD", "AUDCAD", "AUDNZD", "GBPAUD", "EURAUD", "AUDJPY", "AU200"],
    "CAD": ["USDCAD", "CADJPY", "AUDCAD", "GBPCAD", "EURCAD", "CADCHF", "NZDCAD"],
    "NZD": ["NZDUSD", "AUDNZD", "NZDJPY", "GBPNZD", "NZDCAD"],
    "HKD": ["HK50"],
    "OIL": ["WTI", "BRENT"],
}

# =============================================================================
#  LOAD OPTIMIZED PARAMETERS
# =============================================================================
import os
import json

OPTIMIZED_PARAMS_FILE = os.path.join(os.path.dirname(__file__), "config", "optimized_params.json")
OPTIMIZED_PARAMS = {}

if os.path.exists(OPTIMIZED_PARAMS_FILE):
    try:
        with open(OPTIMIZED_PARAMS_FILE, "r") as f:
            OPTIMIZED_PARAMS = json.load(f)
    except Exception as e:
        pass

def get_instrument_params(symbol):
    """
    Get the indicator parameters for an instrument.
    Returns optimized parameters if available, otherwise falls back to market class default.
    """
    if symbol in OPTIMIZED_PARAMS:
        return OPTIMIZED_PARAMS[symbol]
        
    market_class = INSTRUMENTS.get(symbol, {}).get("class", "forex")
    return INDICATOR_PARAMS.get(market_class, INDICATOR_PARAMS["forex"])

# =============================================================================
#  BACKTEST SETTINGS
# =============================================================================
BACKTEST_LOOKBACK_DAYS = 400    # > 1 year of data (for indicator warmup)
BACKTEST_TRADE_PERIOD_DAYS = 365 # 1 year data
BACKTEST_LOT_SIZE = 5.0
BACKTEST_INITIAL_CAPITAL = STARTING_CAPITAL  # Initial capital for backtest
BACKTEST_LEVERAGE_LIST = [10]   # 10x leverage
BACKTEST_LOT_SIZES = {
    10: 5.0,    
}
BACKTEST_MAX_LOSS_PER_TRADE_MAP = {
    10: 5.0,    
}

# Daily hard loss limit (guaranteed max loss of $20 in a single day)
DAILY_HARD_LOSS_LIMIT = 20.0   # Stop ALL trading if daily loss >= $20 (10% of $200 balance)

# =============================================================================
#  LOGGING
# =============================================================================
LOG_DIR = "logs"
TRADE_LOG_FILE = "logs/trades.csv"
SIGNAL_LOG_FILE = "logs/signals.csv"
BOT_LOG_FILE = "logs/bot.log"

# =============================================================================
#  API RETRY SETTINGS
# =============================================================================
API_MAX_RETRIES = 3
API_RETRY_DELAY = 2             # seconds (base for exponential backoff)
API_TIMEOUT = 30                # seconds
