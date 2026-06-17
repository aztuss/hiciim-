"""
strategiya_g/indicators/order_block.py

Smart Money Concepts (SMC) indikatorları:
- Market Structure (BOS / CHoCH)
- Order Blocks (OB)
- Fair Value Gaps (FVG)
"""

import pandas as pd
import numpy as np

def identify_pivots(df, left_bars=3, right_bars=3):
    """ Təpə (Pivot High) və Dib (Pivot Low) nöqtələrini tapır """
    highs = df['high'].values
    lows = df['low'].values
    
    pivot_highs = np.zeros(len(df), dtype=bool)
    pivot_lows = np.zeros(len(df), dtype=bool)
    
    for i in range(left_bars, len(df) - right_bars):
        is_ph = True
        is_pl = True
        
        for j in range(1, left_bars + 1):
            if highs[i-j] >= highs[i]: is_ph = False
            if lows[i-j] <= lows[i]: is_pl = False
            
        for j in range(1, right_bars + 1):
            if highs[i+j] > highs[i]: is_ph = False
            if lows[i+j] < lows[i]: is_pl = False
            
        pivot_highs[i] = is_ph
        pivot_lows[i] = is_pl
        
    return pivot_highs, pivot_lows

def find_fvgs(df):
    """ Fair Value Gaps (İmbalans) zonalarını tapır """
    highs = df['high'].values
    lows = df['low'].values
    
    bullish_fvgs = []
    bearish_fvgs = []
    
    for i in range(2, len(df)):
        # Bullish FVG: Low of candle 3 > High of candle 1
        if lows[i] > highs[i-2]:
            bullish_fvgs.append({
                'index': i-1,
                'top': lows[i],
                'bottom': highs[i-2],
                'mitigated': False
            })
            
        # Bearish FVG: High of candle 3 < Low of candle 1
        if highs[i] < lows[i-2]:
            bearish_fvgs.append({
                'index': i-1,
                'top': lows[i-2],
                'bottom': highs[i],
                'mitigated': False
            })
            
    return bullish_fvgs, bearish_fvgs

def compute_order_blocks(df):
    """
    Çox sadələşdirilmiş Order Block tapıcısı. 
    Gerçək SMC üçün BOS (Break of Structure) lazımdır. 
    Biz yalnız son Pivot High/Low-ları kəsən impulsiv hərəkətlərin mənbəyini tapacağıq.
    """
    df = df.copy()
    ph, pl = identify_pivots(df, left_bars=5, right_bars=2)
    df['is_ph'] = ph
    df['is_pl'] = pl
    
    order_blocks = []
    
    last_ph_idx = -1
    last_ph_val = -1
    last_pl_idx = -1
    last_pl_val = -1
    
    for i in range(len(df)):
        if df['is_ph'].iloc[i]:
            last_ph_idx = i
            last_ph_val = df['high'].iloc[i]
            
        if df['is_pl'].iloc[i]:
            last_pl_idx = i
            last_pl_val = df['low'].iloc[i]
            
        # Check Break of Structure (BOS)
        # Bullish BOS: Price closes above last Pivot High
        if last_ph_idx != -1 and df['close'].iloc[i] > last_ph_val and i > last_ph_idx + 1:
            # Tapılan BOS üçün Bullish Order Block axtar (sonuncu qırmızı şam)
            for j in range(i, last_ph_idx, -1):
                if df['close'].iloc[j] < df['open'].iloc[j]: # Bearish candle
                    order_blocks.append({
                        'type': 'BULLISH',
                        'start_idx': j,
                        'top': df['high'].iloc[j],
                        'bottom': df['low'].iloc[j],
                        'mitigated': False
                    })
                    break
            last_ph_idx = -1 # Reset to avoid duplicate BOS
            
        # Bearish BOS: Price closes below last Pivot Low
        if last_pl_idx != -1 and df['close'].iloc[i] < last_pl_val and i > last_pl_idx + 1:
            # Tapılan BOS üçün Bearish Order Block axtar (sonuncu yaşıl şam)
            for j in range(i, last_pl_idx, -1):
                if df['close'].iloc[j] > df['open'].iloc[j]: # Bullish candle
                    order_blocks.append({
                        'type': 'BEARISH',
                        'start_idx': j,
                        'top': df['high'].iloc[j],
                        'bottom': df['low'].iloc[j],
                        'mitigated': False
                    })
                    break
            last_pl_idx = -1
            
    # Remove mitigated OBs inside the loop? 
    # For backtesting, we usually check mitigation dynamically at the current bar.
    return order_blocks

def get_active_zones(df_daily, df_4h, current_dt):
    """
    Verilmiş vaxt üçün aktiv (mitigated olmayan) zona və OB-ləri qaytarır.
    """
    past_daily = df_daily[df_daily['datetime'] <= current_dt]
    past_4h = df_4h[df_4h['datetime'] <= current_dt]
    
    if len(past_4h) < 20:
        return []
        
    obs = compute_order_blocks(past_4h)
    
    # Filter unmitigated
    active_obs = []
    for ob in obs:
        ob_start_dt = past_4h['datetime'].iloc[ob['start_idx']]
        subsequent_price = past_4h[past_4h['datetime'] > ob_start_dt]
        
        mitigated = False
        if ob['type'] == 'BULLISH':
            if len(subsequent_price) > 0 and subsequent_price['low'].min() <= ob['top']:
                mitigated = True
        else:
            if len(subsequent_price) > 0 and subsequent_price['high'].max() >= ob['bottom']:
                mitigated = True
                
        if not mitigated:
            active_obs.append(ob)
            
    return active_obs
