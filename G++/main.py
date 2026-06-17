"""
main.py — Trading bot entry point.

Initializes the broker API, sets up the scheduler, and runs the
main trading loop on every H1 candle close.

Usage:
    python main.py              # Start the live bot
    python main.py --backtest   # Run backtesting instead
"""

import os
import sys
import io
import time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
import logging
import argparse
from datetime import datetime, timezone

import schedule

# Ensure the trading_bot package is importable
sys.path.insert(0, os.path.dirname(__file__))

import config
from broker.capital_api import CapitalAPI
from data.fetcher import fetch_ohlcv
from signals.ob_scorer import score_instrument, get_atr_value
from filters.session import is_session_active
from filters.correlation import is_correlated_blocked
from filters.news import should_block_trade
from filters.market_hours import is_market_closed
from filters.stocks import check_stock_filters
from trade.manager import TradeManager
from trade.partial_close import PartialCloseManager
from trade.risk_manager import RiskManager
from trade.performance import PerformanceTracker

# =============================================================================
#  Logging Setup
# =============================================================================
os.makedirs(config.LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.BOT_LOG_FILE, mode="a", encoding="utf-8"),
    ],
)
logger = logging.getLogger("TradingBot")


# =============================================================================
#  Global instances
# =============================================================================
api = None
trade_manager = None
partial_close_manager = None
risk_manager = None
performance_tracker = None


def initialize():
    """Initialize API connection and managers."""
    global api, trade_manager, partial_close_manager, risk_manager, performance_tracker

    logger.info("=" * 60)
    logger.info("TRADING BOT INITIALIZING")
    logger.info(f"Environment: {config.ENVIRONMENT.upper()}")
    logger.info(f"Instruments: {len(config.INSTRUMENTS)}")
    logger.info(f"Max Loss per trade: ${config.MAX_LOSS_PER_TRADE}")
    logger.info(f"Leverage: x{config.LEVERAGE}")
    logger.info("=" * 60)

    api = CapitalAPI()
    if not api.create_session():
        logger.error("FATAL: Could not authenticate with Capital.com. Exiting.")
        sys.exit(1)

    risk_manager = RiskManager(api)
    performance_tracker = PerformanceTracker()

    # Update initial capital from API if available
    account_info = api.get_account_info()
    if account_info and "accounts" in account_info and account_info["accounts"]:
        balance_obj = account_info["accounts"][0].get("balance", config.STARTING_CAPITAL)
        balance = balance_obj.get("balance", config.STARTING_CAPITAL) if isinstance(balance_obj, dict) else balance_obj
        # Set the initial capital to the actual account balance to prevent false "daily loss"
        balance = float(balance)
        risk_manager.initial_capital = balance
        risk_manager.current_capital = balance
        risk_manager.peak_capital = balance
        logger.info(f"Live account balance: ${balance}")

    trade_manager = TradeManager(
        api, 
        risk_manager=risk_manager, 
        performance_tracker=performance_tracker
    )
    partial_close_manager = PartialCloseManager(trade_manager)

    logger.info("Bot initialized successfully. Waiting for next H1 candle close...")


def run_cycle():
    """
    Main trading cycle — runs once per H1 candle close.

    For each instrument:
        1. Check session filter
        2. Check correlation filter
        3. Check news filter
        4. Fetch H1 + H4 data
        5. Score signal
        6. Execute or skip trade
        7. Log everything
    """
    cycle_start = datetime.now(timezone.utc)
    logger.info(f"\n{'='*60}")
    logger.info(f"CYCLE START: {cycle_start.strftime('%Y-%m-%d %H:%M UTC')}")
    logger.info(f"{'='*60}")

    # Refresh API session
    api._ensure_session()

    # Update account balance for risk manager
    account_info = api.get_account_info()
    if account_info and "accounts" in account_info and account_info["accounts"]:
        balance_obj = account_info["accounts"][0].get("balance", risk_manager.current_capital)
        balance = balance_obj.get("balance", risk_manager.current_capital) if isinstance(balance_obj, dict) else balance_obj
        risk_manager.update_capital(balance, cycle_start)

    # Manage existing trades (partial close / break-even)
    partial_close_manager.check_and_manage()

    # Generate daily performance report
    performance_tracker.generate_daily_report()

    # Get current open positions for filter checks
    open_positions = trade_manager.get_open_position_list()
    logger.info(f"Open positions: {len(open_positions)}")
    
    # Account Risk Limits
    allowed, limit_reason = risk_manager.is_trading_allowed(len(open_positions), 0)
    if not allowed:
        logger.warning(f"GLOBAL SKIP: {limit_reason}")
        return

    signals_checked = 0
    trades_opened = 0
    trades_skipped = 0

    candidates = []

    for symbol in config.INSTRUMENTS:
        if not config.INSTRUMENTS[symbol].get("active", True):
            continue

        signals_checked += 1

        # ----- Check Performance Pauses -----
        if performance_tracker.is_paused(symbol):
            logger.info(f"[{symbol}] SKIP: Paused due to poor performance")
            trades_skipped += 1
            continue

        # ----- Filter 1: Session -----
        session_active, session_name, session_reason = is_session_active(
            symbol, cycle_start
        )
        if not session_active:
            logger.debug(f"[{symbol}] SKIP (session): {session_reason}")
            _log_skipped_signal(symbol, f"Session filter: {session_reason}")
            trades_skipped += 1
            continue

        # ----- Filter 3: News -----
        news_blocked, news_reason, lot_multiplier = should_block_trade(
            symbol, cycle_start
        )
        if news_blocked:
            logger.warning(f"[{symbol}] ⛔ TRADE BLOCKED (news): {news_reason}")
            _log_skipped_signal(symbol, f"News block: {news_reason}")
            trades_skipped += 1
            continue
        elif lot_multiplier < 1.0:
            logger.info(f"[{symbol}] 🟠 LOT REDUCED {lot_multiplier*100:.0f}% (news): {news_reason}")

        # ----- Filter 4: Market Closed Window -----
        mkt_closed, mkt_reason = is_market_closed(symbol, cycle_start)
        if mkt_closed:
            logger.info(f"[{symbol}] SKIP (market closed): {mkt_reason}")
            _log_skipped_signal(symbol, f"Market closed: {mkt_reason}")
            trades_skipped += 1
            continue

        # ----- Fetch data -----
        market_class = config.INSTRUMENTS[symbol]["class"]
        epic = config.INSTRUMENTS[symbol]["epic"]
        
        # ----- Filter 5: Stocks Specific Filters -----
        if market_class == "stocks":
            if not check_stock_filters(symbol):
                _log_skipped_signal(symbol, "Stocks filter: Failed fundamental checks")
                trades_skipped += 1
                continue

        try:
            df_h1 = fetch_ohlcv(api, epic, resolution="HOUR", bars=300)
            df_h4 = fetch_ohlcv(api, epic, resolution="HOUR_4", bars=100)
            df_d1 = fetch_ohlcv(api, epic, resolution="DAY", bars=60)
        except Exception as e:
            logger.error(f"[{symbol}] Data fetch error: {e}")
            trades_skipped += 1
            continue

        if df_h1.empty or df_h4.empty:
            logger.warning(f"[{symbol}] Empty data — skipping")
            trades_skipped += 1
            continue

        # D1 is optional — empty is allowed (will return NONE trend)
        if df_d1 is None or df_d1.empty:
            df_d1 = None

        # ----- Score signal -----
        signal = score_instrument(symbol, df_h1, df_h4, df_d1)

        # Log every signal (including skipped)
        trade_manager.log_signal(signal)

        # ----- Check for Signal Reversal (Auto-Exit) -----
        if trade_manager.has_open_trade(symbol):
            open_trade = trade_manager.open_trades[symbol]
            curr_dir = open_trade["direction"]
            new_dir = signal["direction"]
            
            # If market direction changed (e.g. LONG to SHORT)
            if curr_dir != "NONE" and new_dir != "NONE" and new_dir != curr_dir:
                logger.warning(
                    f"[{symbol}] 🔄 SIGNAL REVERSAL! Trade is {curr_dir}, but new signal is {new_dir}. Closing immediately."
                )
                trade_manager.close_trade(symbol, reason=f"Signal Reversal ({curr_dir} -> {new_dir})")
                # Update open positions variable after closing
                open_positions = trade_manager.get_open_position_list()

        if signal["action"] == "SKIP":
            logger.info(
                f"[{symbol}] SKIP: {signal.get('skip_reason', 'Score too low')} "
                f"| Score={signal['score']}/6 | H4={signal['h4_trend']} "
                f"| H1={signal['h1_direction']}"
            )
            trades_skipped += 1
            continue

        # ----- SMC Entry Strength Check -----
        market_structure = signal.get("market_structure", {})
        entry_strength = market_structure.get("entry_strength", 0.0)
        if entry_strength < 0.55:
            logger.info(
                f"[{symbol}] SKIP: Weak market structure (Strength: {entry_strength:.2f} < 0.55)"
            )
            _log_skipped_signal(symbol, f"Weak structure: {entry_strength:.2f} < 0.55")
            trades_skipped += 1
            continue

        candidates.append({
            "symbol": symbol,
            "signal": signal,
            "df_h1": df_h1,
            "market_class": market_class,
            "lot_multiplier": lot_multiplier,
            "entry_strength": entry_strength,
        })

    # ----- Evaluate and Execute Candidates -----
    # Sort candidates by score descending, then entry_strength descending
    # This guarantees that the strongest, most confident signals are opened first.
    candidates.sort(key=lambda x: (x["signal"]["score"], x["entry_strength"]), reverse=True)

    for cand in candidates:
        symbol = cand["symbol"]
        signal = cand["signal"]
        df_h1 = cand["df_h1"]
        market_class = cand["market_class"]
        lot_multiplier = cand["lot_multiplier"]

        # ----- Filter 2: Correlation -----
        # Because we process strongest signals first, if Bitcoin (strong) opens, 
        # Solana (weaker) will be blocked here.
        corr_blocked, corr_reason = is_correlated_blocked(
            symbol, open_positions
        )
        if corr_blocked:
            logger.info(f"[{symbol}] SKIP (correlation): {corr_reason}")
            _log_skipped_signal(symbol, f"Correlation: {corr_reason}")
            trades_skipped += 1
            continue

        # ----- Determine lot size -----
        # 1. Base on ATR and Account Risk
        atr_value = get_atr_value(df_h1, market_class)

        if atr_value is None or atr_value == 0:
            logger.warning(f"[{symbol}] No valid ATR — skipping")
            trades_skipped += 1
            continue
            
        # Change ATR check to percentage instead of absolute (to fix low-price coins like MATIC)
        current_price = df_h1['close'].iloc[-1]
        atr_pct = atr_value / current_price
        if atr_pct < 0.0005: # Minimum 0.05% movement required
            logger.info(f"[{symbol}] SKIP: ATR % ({atr_pct:.5f}) below minimum (0.0005)")
            trades_skipped += 1
            continue

        base_lot = risk_manager.calculate_lot_size(symbol, atr_value)
        
        # Apply score-based lot sizes (FULL vs REDUCED)
        if signal.get("action") == "REDUCED_LOT" and getattr(config, 'SCORE_REDUCED_LOT_SIZE', None) is not None:
            base_lot = config.SCORE_REDUCED_LOT_SIZE
        
        # 3. News multiplier
        lot_size = base_lot * lot_multiplier
        
        # 4. Performance multiplier
        perf_mult = performance_tracker.get_lot_multiplier(symbol)
        lot_size = round(lot_size * perf_mult, 2)

        if lot_size < 1:
            logger.info(f"[{symbol}] SKIP: Lot size ({lot_size}) too small after modifiers")
            trades_skipped += 1
            continue

        # ----- Execute trade -----
        entry_price = df_h1.iloc[-1]["close"]

        trade_info = trade_manager.open_trade(
            symbol=symbol,
            direction=signal["direction"],
            lot_size=lot_size,
            atr_value=atr_value,
            entry_price=entry_price,
            score=signal["score"],
            confidence=signal["confidence"],
            market_structure=signal.get("market_structure", {}),  # Add market structure
        )

        if trade_info:
            trades_opened += 1
            # Update open positions for correlation checks
            open_positions = trade_manager.get_open_position_list()
        else:
            logger.error(f"[{symbol}] Failed to open trade")
            trades_skipped += 1

    # ----- Cycle summary -----
    logger.info(f"\nCYCLE COMPLETE: "
                f"Checked={signals_checked} | "
                f"Opened={trades_opened} | "
                f"Skipped={trades_skipped} | "
                f"Total open={len(trade_manager.open_trades)}")


def _log_skipped_signal(symbol, reason):
    """Log a skipped signal (filtered before scoring)."""
    trade_manager.log_signal({
        "symbol": symbol,
        "direction": "NONE",
        "score": 0,
        "confidence": 0,
        "action": "SKIP",
        "skip_reason": reason,
        "h4_trend": "N/A",
        "h1_direction": "N/A",
        "indicator_details": {},
        "market_structure": {},  # Add empty market structure for consistency
    })


def run_market_pulse():
    """Hər 15 dəqiqədən bir aktiv bazarların vəziyyətini (faiz ehtimalını) ekrana yazdırır."""
    logger.info("=" * 60)
    logger.info("📊 MARKET PULSE (15 dəqiqəlik Analiz) 📊")
    
    # Əsas aktivlərə (gümüş, kripto, indekslər) baxırıq
    symbols_to_check = [sym for sym, details in config.INSTRUMENTS.items() if details.get("active")]
    # Çox qarışıq olmasın deyə ancaq bəzilərini (məs. XAGUSD, BTCUSD, EURUSD) də göstərə bilərik,
    # amma hələlik əsas volatility olanları yoxlayaq:
    pulse_symbols = ["XAGUSD", "BTCUSD", "EURUSD", "US100", "SOLUSD"]
    
    for symbol in pulse_symbols:
        if symbol not in config.INSTRUMENTS or not config.INSTRUMENTS[symbol]["active"]:
            continue
            
        epic = config.INSTRUMENTS[symbol]["epic"]
        try:
            df_h1 = fetch_ohlcv(api, epic, resolution="HOUR", bars=210)  # Need 200+ for scorer
            df_h4 = fetch_ohlcv(api, epic, resolution="HOUR_4", bars=100)
            if df_h1.empty or df_h4.empty:
                continue
                
            signal = score_instrument(symbol, df_h1, df_h4, None) # D1-i atlayırıq ki, sürətli olsun
            
            direction = signal.get("direction", "NONE")
            score = signal.get("score", 0)
            confidence = signal.get("confidence", 0)
            
            if direction == "LONG":
                dir_text = "QALXMA (LONG) 📈"
            elif direction == "SHORT":
                dir_text = "DÜŞMƏ (SHORT) 📉"
            else:
                dir_text = "QƏRARSIZ ➖"
                
            # SMC gücünü də əlavə edək (0.0 - 1.0 arasıdır, faizə çevirək)
            smc_strength = signal.get("market_structure", {}).get("entry_strength", 0.0) * 100
            
            # Ümumi ehtimalı (Score confidence + SMC gücü) / 2 kimi hesablayaq ki, daha realistik olsun
            final_prob = (confidence + smc_strength) / 2 if direction != "NONE" else 0
            
            if direction != "NONE":
                logger.info(f"⚡ [PULSE] {symbol:<8} | İstiqamət: {dir_text:<15} | Ehtimal: {final_prob:.1f}%")
            else:
                logger.info(f"⚡ [PULSE] {symbol:<8} | İstiqamət: {dir_text:<15} | Ehtimal: Təyinsiz")
                
        except Exception as e:
            continue
            
    logger.info("=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Algorithmic Trading Bot")
    parser.add_argument(
        "--backtest", action="store_true",
        help="Run backtesting instead of live trading"
    )
    parser.add_argument(
        "--once", action="store_true",
        help="Run a single cycle then exit (for testing)"
    )
    args = parser.parse_args()

    if args.backtest:
        # Run backtesting engine
        from backtest.engine import BacktestEngine
        logging.basicConfig(level=logging.INFO)
        engine = BacktestEngine()
        engine.run_all()
        return

    # Live trading mode
    initialize()

    if args.once:
        # Single cycle for testing
        run_cycle()
        logger.info("Single cycle complete. Exiting.")
        return

    # Schedule the bot to run at the top of every hour (H1 candle close)
    schedule.every().hour.at(":01").do(run_cycle)
    
    # Bazar Nəbzi (Market Pulse) üçün timer — hər 15 dəqiqədən bir
    schedule.every(15).minutes.do(run_market_pulse)

    logger.info("Scheduler started. Running every hour at :01 past (Pulse every 15m).")
    logger.info("Press Ctrl+C to stop.\n")

    # Run first cycle immediately
    run_cycle()
    run_market_pulse()

    # Keep running
    try:
        while True:
            schedule.run_pending()
            time.sleep(10)
    except KeyboardInterrupt:
        logger.info("\nBot stopped by user. Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
