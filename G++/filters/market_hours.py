"""
filters/market_hours.py — Capital.com bağlı pəncərə filtri.

Capital.com hər gün 21:00–21:05 UTC arasında kripto bazarlarını bağlayır.
Bu modul trade göndərməzdən əvvəl həmin pəncərəni yoxlayır.
"""

import logging
from datetime import datetime, timezone

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

logger = logging.getLogger(__name__)


def is_market_closed(symbol: str, current_utc: datetime = None) -> tuple[bool, str]:
    """
    Capital.com-un bağlı saat pəncərələrinə əsasən bazarın bağlı olub
    olmadığını yoxlayır.

    Args:
        symbol:      Instrument simvolu (məs. "BTCUSD")
        current_utc: Cari UTC vaxtı (default: indi)

    Returns:
        (is_closed: bool, reason: str)
        is_closed=True → trade BLOK edilsin
    """
    if current_utc is None:
        current_utc = datetime.now(timezone.utc)

    market_class = config.INSTRUMENTS.get(symbol, {}).get("class", "forex")
    
    # Həftə sonu (Weekend) filtri: Kripto xaric hər şey şənbə-bazar bağlıdır
    # Forex, Indices, Commodities, Stocks adətən Cümə 21:00-dan Bazar 21:00-a kimi bağlı olur (UTC)
    if market_class != "crypto":
        weekday = current_utc.weekday()
        hour = current_utc.hour
        
        is_weekend_closed = False
        if weekday == 5:  # Şənbə (Saturday)
            is_weekend_closed = True
        elif weekday == 4 and hour >= 21:  # Cümə (Friday) 21:00+
            is_weekend_closed = True
        elif weekday == 6 and hour < 21:  # Bazar (Sunday) < 21:00
            is_weekend_closed = True
            
        if is_weekend_closed:
            reason = f"{symbol} is closed for weekend (Friday 21:00 UTC to Sunday 21:00 UTC)"
            logger.info(f"[{symbol}] Market closed (weekend)")
            return True, reason

    windows = getattr(config, "MARKET_CLOSED_WINDOWS", {}).get(symbol)
    if not windows:
        return False, ""

    current_time_str = current_utc.strftime("%H:%M")
    current_h = current_utc.hour
    current_m = current_utc.minute
    current_total = current_h * 60 + current_m

    for (start_str, end_str) in windows:
        start_h, start_m = map(int, start_str.split(":"))
        end_h, end_m = map(int, end_str.split(":"))
        start_total = start_h * 60 + start_m
        end_total = end_h * 60 + end_m

        # Gecəyarısını keçən pəncərələr üçün (məs. 23:50 → 00:10)
        if start_total <= end_total:
            in_window = start_total <= current_total <= end_total
        else:
            in_window = current_total >= start_total or current_total <= end_total

        if in_window:
            reason = (
                f"{symbol} is closed by Capital.com "
                f"({start_str}–{end_str} UTC) — current time: {current_time_str} UTC"
            )
            logger.info(f"[{symbol}] Market closed window: {start_str}–{end_str} UTC")
            return True, reason

    return False, ""
