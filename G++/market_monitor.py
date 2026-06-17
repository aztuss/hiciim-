import os
import sys
import time
import logging
import argparse
from datetime import datetime, timezone
import schedule

# Ensure the trading_bot package is importable
sys.path.insert(0, os.path.dirname(__file__))

import config
from broker.capital_api import CapitalAPI
from data.fetcher import fetch_ohlcv
from signals.scorer import score_instrument

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("MarketMonitor")

api = None

def init_api():
    global api
    api = CapitalAPI()
    if not api.create_session():
        logger.error("FATAL: Could not authenticate with Capital.com. Exiting.")
        sys.exit(1)

def run_monitor():
    cycle_start = datetime.now(timezone.utc)
    print("\n" + "="*80)
    print(f"MARKET MONITOR DASHBOARD - {cycle_start.strftime('%Y-%m-%d %H:%M UTC')}")
    print("="*80)
    print(f"{'SYMBOL':<10} | {'CLASS':<12} | {'H4 TREND':<10} | {'H1 DIR':<10} | {'RSI':<6} | {'ADX':<6} | {'SCORE':<5} | {'ENTRY STR':<9}")
    print("-" * 80)

    api._ensure_session()

    for symbol, info in config.INSTRUMENTS.items():
        if not info.get("active", True):
            continue

        epic = info["epic"]
        market_class = info["class"]

        try:
            df_h1 = fetch_ohlcv(api, epic, resolution="HOUR", bars=300)
            df_h4 = fetch_ohlcv(api, epic, resolution="HOUR_4", bars=100)
        except Exception as e:
            print(f"{symbol:<10} | Error fetching data: {e}")
            continue

        if df_h1.empty or df_h4.empty:
            print(f"{symbol:<10} | No data available")
            continue

        signal = score_instrument(symbol, df_h1, df_h4)
        
        h4_trend = signal.get("h4_trend", "N/A")
        h1_dir = signal.get("h1_direction", "N/A")
        score = signal.get("score", 0)
        
        ind_details = signal.get("indicator_details", {})
        rsi = ind_details.get("rsi", 0.0)
        adx = ind_details.get("adx", 0.0)
        
        market_structure = signal.get("market_structure", {})
        entry_strength = market_structure.get("entry_strength", 0.0)
        
        print(f"{symbol:<10} | {market_class:<12} | {h4_trend:<10} | {h1_dir:<10} | {rsi:<6.1f} | {adx:<6.1f} | {score:<5} | {entry_strength:<9.2f}")

    print("="*80)
    print("Dashboard update complete. Waiting for next interval...")


def main():
    parser = argparse.ArgumentParser(description="Market Monitor Dashboard")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    args = parser.parse_args()

    init_api()

    if args.once:
        run_monitor()
        return

    # Run immediately, then every 30 minutes
    run_monitor()
    
    schedule.every(30).minutes.do(run_monitor)
    
    logger.info("Market Monitor started. Updating every 30 minutes...")
    try:
        while True:
            schedule.run_pending()
            time.sleep(10)
    except KeyboardInterrupt:
        print("\nMonitor stopped.")

if __name__ == "__main__":
    main()
