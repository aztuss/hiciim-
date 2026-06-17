"""
indicators/stocks.py — Stocks indicator computation and scoring.

Indicators: SMA(200), ADX(14), RSI(14), ATR(14), MACD(12,26,9), VWAP
"""

import pandas as pd
import logging
from indicators.base import (
    compute_sma, compute_adx, compute_rsi, compute_atr,
    compute_macd, compute_dpo,
    check_trend_ma, check_adx, check_rsi, check_macd,
    check_dpo, check_institutional_volume, check_atr_trend, determine_direction,
)

logger = logging.getLogger(__name__)


def compute_indicators(df, params):
    """
    Compute all stocks indicators on the given DataFrame.

    Args:
        df: OHLCV DataFrame
        params: Indicator parameters from config.INDICATOR_PARAMS["stocks"]

    Returns:
        DataFrame with indicator columns added.
    """
    df = df.copy()

    # Trend MA (SMA 200)
    compute_sma(df, params["trend_ma_period"])

    # ADX
    compute_adx(df, params["adx_period"])

    # RSI
    compute_rsi(df, params["rsi_period"])

    # ATR
    compute_atr(df, params["atr_period"])

    # MACD
    compute_macd(df, params["macd_fast"], params["macd_slow"], params["macd_signal"])

    # DPO
    compute_dpo(df, params["dpo_period"])

    return df


def score_signal(df, params):
    """
    Score the current signal for a stocks instrument.

    Scoring (7 indicators, 1 point each):
        1. Trend MA (SMA 200): price above/below
        2. ADX(14): above threshold (20)
        3. RSI(14): in long zone (40-70) or short zone (30-60)
        4. MACD histogram: positive/negative
        5. DPO: oversold/overbought (<-1% / >1%)
        6. Institutional Volume: Volume > 2x average
        7. ATR trend: volatility expanding

    Args:
        df: DataFrame with indicators computed
        params: Indicator parameters

    Returns:
        (direction, score, details) tuple
    """
    direction = determine_direction(df, params)
    if direction == "NONE":
        return "NONE", 0, {"reason": "No clear direction"}

    details = {}

    # 1. Trend MA
    details["trend_ma"] = check_trend_ma(df, params, direction)

    # 2. ADX
    details["adx"] = check_adx(df, params)

    # 3. RSI
    details["rsi"] = check_rsi(df, params, direction)

    # 4. MACD histogram
    details["macd"] = check_macd(df, direction)

    # 5. DPO
    details["dpo"] = check_dpo(df, direction)
    
    # 6. Institutional Volume
    details["institutional_volume"] = check_institutional_volume(df)

    # 7. ATR trend
    details["atr_trend"] = check_atr_trend(df, params, direction)

    score = sum(details.values())
    return direction, score, details
