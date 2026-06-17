import logging
import pandas as pd
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from indicators.order_block import compute_order_blocks

logger = logging.getLogger(__name__)

def is_bullish_reversal_candle(row):
    body = abs(row['close'] - row['open'])
    lower_wick = min(row['open'], row['close']) - row['low']
    upper_wick = row['high'] - max(row['open'], row['close'])
    total_range = row['high'] - row['low']
    
    if total_range == 0: return False
    
    # Hammer: Long lower wick, small upper wick
    if lower_wick > body * 2 and upper_wick < body:
        return True
    
    # Bullish Engulfing / Strong bullish candle
    if row['close'] > row['open'] and body > total_range * 0.6:
        return True
        
    return False

def is_bearish_reversal_candle(row):
    body = abs(row['close'] - row['open'])
    lower_wick = min(row['open'], row['close']) - row['low']
    upper_wick = row['high'] - max(row['open'], row['close'])
    total_range = row['high'] - row['low']
    
    if total_range == 0: return False
    
    # Shooting Star: Long upper wick, small lower wick
    if upper_wick > body * 2 and lower_wick < body:
        return True
        
    # Bearish Engulfing / Strong bearish candle
    if row['close'] < row['open'] and body > total_range * 0.6:
        return True
        
    return False

def get_atr_value(df_h1, market_class):
    # Calculate a simple 14-period ATR if missing
    df = df_h1.copy()
    df['tr'] = df[['high']].values - df[['low']].values
    atr = df['tr'].rolling(14).mean().iloc[-1]
    return float(atr) if not pd.isna(atr) else (df['close'].iloc[-1] * 0.002)

def score_instrument(symbol, df_h1, df_h4, df_d1=None):
    """
    Score the instrument purely based on Order Block strategy.
    """
    result = {
        "symbol": symbol,
        "direction": "NONE",
        "score": 0,
        "confidence": 0.0,
        "action": "SKIP",
        "skip_reason": None,
        "h4_trend": "NONE",
        "h1_direction": "NONE",
        "indicator_details": {},
        "market_structure": {"entry_strength": 0.0},
        "sl": None,
        "tp1": None,
        "tp2": None,
        "tp3": None
    }

    if df_h4 is None or len(df_h4) < 20 or df_h1 is None or len(df_h1) < 20:
        result["skip_reason"] = "Insufficient data"
        return result

    # 1. Compute all OBs on 4H
    all_obs = compute_order_blocks(df_h4)
    if not all_obs:
        result["skip_reason"] = "No OBs found"
        return result

    # Calculate mitigation times
    for ob in all_obs:
        ob['start_dt'] = df_h4['datetime'].iloc[ob['start_idx']]
        ob['mitigated_dt'] = pd.NaT
        subsequent = df_h4[df_h4['datetime'] > ob['start_dt']]
        
        if ob['type'] == 'BULLISH':
            invalid_points = subsequent[subsequent['low'] < ob['bottom']]
            if not invalid_points.empty:
                ob['mitigated_dt'] = invalid_points.iloc[0]['datetime']
        else:
            invalid_points = subsequent[subsequent['high'] > ob['top']]
            if not invalid_points.empty:
                ob['mitigated_dt'] = invalid_points.iloc[0]['datetime']

    current_bar = df_h1.iloc[-1]
    current_dt = current_bar['datetime']
    low = current_bar['low']
    high = current_bar['high']
    close = current_bar['close']

    # Find active OBs
    active_obs = [
        ob for ob in all_obs 
        if ob['start_dt'] <= current_dt and (pd.isna(ob['mitigated_dt']) or ob['mitigated_dt'] > current_dt)
    ]

    for ob in active_obs:
        if ob['type'] == 'BULLISH':
            if low <= ob['top'] and close >= ob['bottom']:
                if is_bullish_reversal_candle(current_bar):
                    entry_price = close
                    sl = ob['bottom'] - (ob['top'] - ob['bottom']) * 0.1
                    if entry_price <= sl: continue
                    
                    risk = entry_price - sl
                    result.update({
                        "direction": "LONG",
                        "score": 6,
                        "confidence": 95.0,
                        "action": "FULL_LOT",
                        "market_structure": {"entry_strength": 1.0, "ob_zone": (ob['top'], ob['bottom'])},
                        "sl": round(sl, 5),
                        "tp1": round(entry_price + risk * config.TP1_RR, 5),
                        "tp2": round(entry_price + risk * config.TP2_RR, 5),
                        "tp3": round(entry_price + risk * config.TP3_RR, 5)
                    })
                    logger.info(f"[{symbol}] 🔥 LONG ORDER BLOCK TRIGGERED! Entry: {entry_price}, SL: {sl}")
                    return result

        elif ob['type'] == 'BEARISH':
            if high >= ob['bottom'] and close <= ob['top']:
                if is_bearish_reversal_candle(current_bar):
                    entry_price = close
                    sl = ob['top'] + (ob['top'] - ob['bottom']) * 0.1
                    if entry_price >= sl: continue
                    
                    risk = sl - entry_price
                    result.update({
                        "direction": "SHORT",
                        "score": 6,
                        "confidence": 95.0,
                        "action": "FULL_LOT",
                        "market_structure": {"entry_strength": 1.0, "ob_zone": (ob['top'], ob['bottom'])},
                        "sl": round(sl, 5),
                        "tp1": round(entry_price - risk * config.TP1_RR, 5),
                        "tp2": round(entry_price - risk * config.TP2_RR, 5),
                        "tp3": round(entry_price - risk * config.TP3_RR, 5)
                    })
                    logger.info(f"[{symbol}] 🔥 SHORT ORDER BLOCK TRIGGERED! Entry: {entry_price}, SL: {sl}")
                    return result

    result["skip_reason"] = "Price not in OB or no reversal candle"
    return result
