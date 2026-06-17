"""
indicators/base.py — Common indicator computation utilities.

Provides shared functions used across all market-class indicator modules.
All indicator modules must implement:
  - compute_indicators(df, params) → df with indicator columns
  - score_signal(df, params) → (direction, score, details)
"""

import pandas as pd
import pandas_ta as ta
import logging

logger = logging.getLogger(__name__)


def compute_ema(df, period, col="close"):
    """Compute Exponential Moving Average."""
    df[f"ema_{period}"] = ta.ema(df[col], length=period)
    return df


def compute_sma(df, period, col="close"):
    """Compute Simple Moving Average."""
    df[f"sma_{period}"] = ta.sma(df[col], length=period)
    return df


def compute_adx(df, period=14):
    """Compute Average Directional Index (ADX with +DI and -DI)."""
    adx_df = ta.adx(df["high"], df["low"], df["close"], length=period)
    if adx_df is not None and not adx_df.empty:
        df[f"adx_{period}"] = adx_df[f"ADX_{period}"]
        df[f"dmp_{period}"] = adx_df[f"DMP_{period}"]
        df[f"dmn_{period}"] = adx_df[f"DMN_{period}"]
    return df


def compute_rsi(df, period=14):
    """Compute Relative Strength Index."""
    df[f"rsi_{period}"] = ta.rsi(df["close"], length=period)
    return df


def compute_atr(df, period=14):
    """Compute Average True Range."""
    df[f"atr_{period}"] = ta.atr(df["high"], df["low"], df["close"], length=period)
    return df


def compute_macd(df, fast=12, slow=26, signal=9):
    """Compute MACD, Signal line, and Histogram."""
    macd_df = ta.macd(df["close"], fast=fast, slow=slow, signal=signal)
    if macd_df is not None and not macd_df.empty:
        df["macd"] = macd_df[f"MACD_{fast}_{slow}_{signal}"]
        df["macd_signal"] = macd_df[f"MACDs_{fast}_{slow}_{signal}"]
        df["macd_hist"] = macd_df[f"MACDh_{fast}_{slow}_{signal}"]
    return df


def compute_supertrend(df, period=10, multiplier=3.0):
    """Compute Supertrend indicator."""
    st_df = ta.supertrend(
        df["high"], df["low"], df["close"],
        length=period, multiplier=multiplier
    )
    if st_df is not None and not st_df.empty:
        # pandas_ta supertrend columns: SUPERT_period_mult, SUPERTd_period_mult, etc.
        st_col = f"SUPERT_{period}_{multiplier}"
        std_col = f"SUPERTd_{period}_{multiplier}"
        # Find the actual column names (may have float formatting differences)
        for c in st_df.columns:
            if c.startswith("SUPERT_") and "d_" not in c and "l_" not in c and "s_" not in c:
                st_col = c
            elif c.startswith("SUPERTd_"):
                std_col = c
        df["supertrend"] = st_df[st_col]
        df["supertrend_dir"] = st_df[std_col]
    return df


def compute_obv(df):
    """Compute On-Balance Volume."""
    df["obv"] = ta.obv(df["close"], df["volume"])
    return df


def compute_vwap(df):
    """
    Compute Volume-Weighted Average Price (approximation on H1 candles).
    Resets daily.
    """
    # VWAP = cumsum(typical_price * volume) / cumsum(volume)
    # We reset at each new day.
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    tp_vol = typical_price * df["volume"]

    # Group by date for daily reset
    if "datetime" in df.columns:
        dates = df["datetime"].dt.date
    else:
        dates = pd.Series(range(len(df)))

    vwap_values = []
    cum_tp_vol = 0.0
    cum_vol = 0.0
    last_date = None

    for i in range(len(df)):
        current_date = dates.iloc[i]
        if current_date != last_date:
            cum_tp_vol = 0.0
            cum_vol = 0.0
            last_date = current_date

        cum_tp_vol += tp_vol.iloc[i]
        cum_vol += df["volume"].iloc[i]

        if cum_vol > 0:
            vwap_values.append(cum_tp_vol / cum_vol)
        else:
            vwap_values.append(typical_price.iloc[i])

    df["vwap"] = vwap_values
    return df


def compute_bollinger_bands(df, period=20, std=2.0):
    """Compute Bollinger Bands."""
    bb_df = ta.bbands(df["close"], length=period, std=std)
    if bb_df is not None and not bb_df.empty:
        # Columns: BBL, BBM, BBU, BBB, BBP
        for c in bb_df.columns:
            if c.startswith("BBL_"):
                df["bb_lower"] = bb_df[c]
            elif c.startswith("BBM_"):
                df["bb_middle"] = bb_df[c]
            elif c.startswith("BBU_"):
                df["bb_upper"] = bb_df[c]
            elif c.startswith("BBB_"):
                df["bb_bandwidth"] = bb_df[c]
            elif c.startswith("BBP_"):
                df["bb_pctb"] = bb_df[c]
    return df


def get_trend_ma(df, params):
    """Get the trend MA column name and compute it."""
    ma_type = params["trend_ma_type"]
    period = params["trend_ma_period"]
    col_name = f"{ma_type.lower()}_{period}"

    if col_name not in df.columns:
        if ma_type == "EMA":
            compute_ema(df, period)
        else:
            compute_sma(df, period)

    return col_name


def check_trend_ma(df, params, direction):
    """
    Check if price is above/below the trend MA.

    Returns:
        1 if confirms direction, 0 otherwise.
    """
    col = get_trend_ma(df, params)
    if col not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last[col]):
        return 0

    if direction == "LONG":
        return 1 if last["close"] > last[col] else 0
    elif direction == "SHORT":
        return 1 if last["close"] < last[col] else 0
    return 0


def check_adx(df, params):
    """
    Check if ADX is above threshold (trend is strong enough).

    Returns:
        1 if ADX > threshold, 0 otherwise.
    """
    period = params["adx_period"]
    threshold = params["adx_threshold"]
    col = f"adx_{period}"

    if col not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last[col]):
        return 0

    # Volume confirmation: current volume > 20-period average volume
    vol_confirm = True
    if "volume" in df.columns and len(df) >= 20:
        vol_sma = df["volume"].rolling(20).mean().iloc[-1]
        if pd.notna(last["volume"]) and pd.notna(vol_sma) and vol_sma > 0:
            vol_confirm = last["volume"] > vol_sma

    adx_pass = last[col] > threshold
    return 1 if (adx_pass and vol_confirm) else 0


def check_rsi(df, params, direction):
    """
    Check if RSI is in the valid zone for the given direction.

    Returns:
        1 if RSI is in zone, 0 otherwise.
    """
    period = params["rsi_period"]
    col = f"rsi_{period}"

    if col not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last[col]):
        return 0

    rsi_val = last[col]
    if direction == "LONG":
        lo, hi = params["rsi_long_zone"]
        return 1 if lo <= rsi_val <= hi else 0
    elif direction == "SHORT":
        lo, hi = params["rsi_short_zone"]
        return 1 if lo <= rsi_val <= hi else 0
    return 0


def check_macd(df, direction):
    """
    Check MACD histogram direction.

    Returns:
        1 if histogram confirms direction, 0 otherwise.
    """
    if "macd_hist" not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last["macd_hist"]):
        return 0

    if direction == "LONG":
        return 1 if last["macd_hist"] > 0 else 0
    elif direction == "SHORT":
        return 1 if last["macd_hist"] < 0 else 0
    return 0


def check_supertrend(df, direction):
    """
    Check Supertrend direction.
    supertrend_dir: 1 = bullish (price above ST), -1 = bearish.

    Returns:
        1 if confirms direction, 0 otherwise.
    """
    if "supertrend_dir" not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last["supertrend_dir"]):
        return 0

    if direction == "LONG":
        return 1 if last["supertrend_dir"] == 1 else 0
    elif direction == "SHORT":
        return 1 if last["supertrend_dir"] == -1 else 0
    return 0


def check_obv(df, direction):
    """
    Check OBV trend (rising = bullish, falling = bearish).
    Uses a 20-period SMA of OBV as reference.

    Returns:
        1 if OBV confirms direction, 0 otherwise.
    """
    if "obv" not in df.columns:
        return 0

    if len(df) < 20:
        return 0

    last = df.iloc[-1]
    obv_sma = df["obv"].rolling(20).mean().iloc[-1]

    if pd.isna(last["obv"]) or pd.isna(obv_sma):
        return 0

    if direction == "LONG":
        return 1 if last["obv"] > obv_sma else 0
    elif direction == "SHORT":
        return 1 if last["obv"] < obv_sma else 0
    return 0


def check_vwap(df, direction):
    """
    Check price vs VWAP.
    LONG: price above VWAP, SHORT: price below VWAP.

    Returns:
        1 if confirms direction, 0 otherwise.
    """
    if "vwap" not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last["vwap"]):
        return 0

    if direction == "LONG":
        return 1 if last["close"] > last["vwap"] else 0
    elif direction == "SHORT":
        return 1 if last["close"] < last["vwap"] else 0
    return 0


def check_bollinger(df, direction):
    """
    Check Bollinger Bands for mean-reversion / breakout signal.
    LONG: price near lower band (bb_pctb < 0.2) or bouncing from it.
    SHORT: price near upper band (bb_pctb > 0.8) or rejecting from it.

    For trend-following context, we check:
    LONG: price above middle band (bullish momentum)
    SHORT: price below middle band (bearish momentum)

    Returns:
        1 if confirms direction, 0 otherwise.
    """
    if "bb_middle" not in df.columns:
        return 0

    last = df.iloc[-1]
    if pd.isna(last["bb_middle"]):
        return 0

    if direction == "LONG":
        return 1 if last["close"] > last["bb_middle"] else 0
    elif direction == "SHORT":
        return 1 if last["close"] < last["bb_middle"] else 0
    return 0


def check_atr_trend(df, params, direction):
    """
    ATR-based volatility confirmation.
    Confirms trade if ATR is above its 20-period SMA (volatility is expanding).
    This isn't direction-specific — it confirms that the market is moving.

    Returns:
        1 if ATR > ATR_SMA (volatility is enough), 0 otherwise.
    """
    period = params["atr_period"]
    col = f"atr_{period}"

    if col not in df.columns:
        return 0

    if len(df) < 20:
        return 1  # Not enough data, give benefit of doubt

    atr_sma = df[col].rolling(20).mean().iloc[-1]
    last_atr = df.iloc[-1][col]

    if pd.isna(last_atr) or pd.isna(atr_sma):
        return 0

    return 1 if last_atr > atr_sma else 0


def is_ema_flat(df, params, lookback=5, threshold=0.0001):
    """
    Check if the EMA slope is flat over the lookback period.
    Default threshold is 0.01% (0.0001) change over 5 bars.
    Returns True if flat, False if clearly trending.
    """
    ma_col = get_trend_ma(df, params)
    if ma_col not in df.columns or len(df) < lookback + 1:
        return True
    
    current_ema = df.iloc[-1][ma_col]
    past_ema = df.iloc[-(lookback+1)][ma_col]
    
    if pd.isna(current_ema) or pd.isna(past_ema) or past_ema == 0:
        return True
        
    pct_change = abs((current_ema - past_ema) / past_ema)
    return pct_change < threshold


def determine_direction(df, params):
    """
    Determine the primary signal direction based on key indicators.
    Uses trend MA + Supertrend + ADX (+DI vs -DI) for direction.

    Returns:
        "LONG", "SHORT", or "NONE"
    """
    last = df.iloc[-1]

    # Check trend MA direction
    ma_col = get_trend_ma(df, params)
    if ma_col not in df.columns or pd.isna(last.get(ma_col)):
        return "NONE"

    above_ma = last["close"] > last[ma_col]

    # Check Supertrend direction
    st_bullish = False
    st_bearish = False
    if "supertrend_dir" in df.columns and not pd.isna(last.get("supertrend_dir")):
        st_bullish = last["supertrend_dir"] == 1
        st_bearish = last["supertrend_dir"] == -1

    # Check DI direction
    adx_period = params["adx_period"]
    dmp_col = f"dmp_{adx_period}"
    dmn_col = f"dmn_{adx_period}"
    di_long = False
    di_short = False
    if dmp_col in df.columns and dmn_col in df.columns:
        if not pd.isna(last.get(dmp_col)) and not pd.isna(last.get(dmn_col)):
            di_long = last[dmp_col] > last[dmn_col]
            di_short = last[dmn_col] > last[dmp_col]

    # Decision: at least 2 of 3 indicators must agree
    long_votes = sum([above_ma, st_bullish, di_long])
    short_votes = sum([not above_ma, st_bearish, di_short])

    if long_votes >= 2:
        return "LONG"
    elif short_votes >= 2:
        return "SHORT"
    return "NONE"


def compute_volume_surge(df, lookback=20):
    """
    Compute volume surge multiplier.
    Compares current volume to SMA of volume over lookback period.
    Returns df with 'volume_surge_mult' column.
    """
    if "volume" in df.columns and len(df) >= lookback:
        df["vol_sma"] = df["volume"].rolling(lookback).mean()
        # Avoid division by zero
        df["volume_surge_mult"] = df["volume"] / df["vol_sma"].replace(0, 0.001)
    else:
        df["volume_surge_mult"] = 1.0
    return df

# =============================================================================
# NEW INDICATORS ADDED FOR OPTIMIZATION
# =============================================================================

def compute_stochastic(df, period=14, smooth_k=3, smooth_d=3):
    """Compute Stochastic Oscillator (K and D lines)."""
    stoch_df = ta.stoch(df["high"], df["low"], df["close"], k=period, d=smooth_d, smooth_k=smooth_k)
    if stoch_df is not None and not stoch_df.empty:
        k_col = [c for c in stoch_df.columns if c.startswith("STOCHk")][0]
        d_col = [c for c in stoch_df.columns if c.startswith("STOCHd")][0]
        df["stoch_k"] = stoch_df[k_col]
        df["stoch_d"] = stoch_df[d_col]
    return df

def check_stochastic(df, direction):
    """Check if Stochastic is oversold/overbought."""
    if "stoch_k" not in df.columns: return 0
    last_k = df.iloc[-1]["stoch_k"]
    if pd.isna(last_k): return 0
    
    if direction == "LONG" and last_k < 20: return 1
    if direction == "SHORT" and last_k > 80: return 1
    return 0

def compute_cci(df, period=20):
    """Compute Commodity Channel Index."""
    cci_res = ta.cci(df["high"], df["low"], df["close"], length=period)
    if cci_res is not None and not cci_res.empty:
        if isinstance(cci_res, pd.DataFrame):
            col = [c for c in cci_res.columns if c.startswith("CCI")][0]
            df["cci"] = cci_res[col]
        else:
            df["cci"] = cci_res
    return df

def check_cci(df, direction):
    """Check CCI for extreme values (potential reversals/divergences)."""
    if "cci" not in df.columns: return 0
    last_cci = df.iloc[-1]["cci"]
    if pd.isna(last_cci): return 0
    
    if direction == "LONG" and last_cci < -100: return 1
    if direction == "SHORT" and last_cci > 100: return 1
    return 0

def check_bollinger_bandwidth(df, min_bandwidth=12.0):
    """Check if Bollinger Bandwidth is above the threshold (volatility expansion)."""
    if "bb_bandwidth" not in df.columns: return 0
    last_bw = df.iloc[-1]["bb_bandwidth"]
    if pd.isna(last_bw): return 0
    
    return 1 if last_bw > min_bandwidth else 0

def compute_price_action_strength(df):
    """Compute simple price action strength based on candle body size comparison."""
    if len(df) < 2:
        df["pa_strength"] = "Normal"
        return df
        
    df["body_size"] = abs(df["close"] - df["open"])
    df["body_size_prev"] = df["body_size"].shift(1)
    
    pa_strength = []
    for i in range(len(df)):
        if i < 1 or pd.isna(df["body_size_prev"].iloc[i]):
            pa_strength.append("Normal")
            continue
            
        curr_body = df["body_size"].iloc[i]
        prev_body = df["body_size_prev"].iloc[i]
        curr_open = df["open"].iloc[i]
        curr_close = df["close"].iloc[i]
        
        if curr_close > curr_open and curr_body > prev_body * 1.2:
            pa_strength.append("Strong bullish")
        elif curr_close < curr_open and curr_body > prev_body * 1.2:
            pa_strength.append("Strong bearish")
        else:
            pa_strength.append("Normal")
            
    df["pa_strength"] = pa_strength
    return df

def check_price_action(df, direction):
    """Check if price action supports the direction."""
    if "pa_strength" not in df.columns: return 0
    last_pa = df.iloc[-1]["pa_strength"]
    
    if direction == "LONG" and last_pa == "Strong bullish": return 1
    if direction == "SHORT" and last_pa == "Strong bearish": return 1
    return 0

def compute_volume_profile(df, levels=10, lookback=100):
    """Compute Point of Control (POC) using Volume Profile over lookback period."""
    if "volume" not in df.columns or len(df) < lookback:
        df["vp_poc"] = df["close"]
        return df
        
    pocs = [df["close"].iloc[i] for i in range(lookback-1)]
    
    for i in range(lookback-1, len(df)):
        window = df.iloc[i-lookback+1:i+1]
        high_max = window["high"].max()
        low_min = window["low"].min()
        price_range = high_max - low_min
        
        if price_range == 0:
            pocs.append(df["close"].iloc[i])
            continue
            
        step = price_range / levels
        po_count = {}
        
        for j in range(levels):
            level_bottom = low_min + (j * step)
            level_top = level_bottom + step
            
            # Approximate volume for this level
            level_vol = window[(window["low"] <= level_top) & (window["high"] >= level_bottom)]["volume"].sum()
            po_count[level_bottom + (step/2)] = level_vol
            
        poc = max(po_count, key=po_count.get) if po_count else df["close"].iloc[i]
        pocs.append(poc)
        
    df["vp_poc"] = pocs
    return df

def compute_pivot_points(df):
    """Compute classic pivot points from previous day's data."""
    # Since we operate on H1 data, we approximate daily pivots using rolling 24h
    df["pp_p"] = (df["high"].rolling(24).max().shift(1) + df["low"].rolling(24).min().shift(1) + df["close"].shift(1)) / 3
    df["pp_r1"] = (2 * df["pp_p"]) - df["low"].rolling(24).min().shift(1)
    df["pp_s1"] = (2 * df["pp_p"]) - df["high"].rolling(24).max().shift(1)
    return df

def check_pivot_points(df, direction):
    """Check if price is bouncing from S1 or rejecting from R1."""
    if "pp_s1" not in df.columns or "pp_r1" not in df.columns: return 0
    last_close = df.iloc[-1]["close"]
    last_open = df.iloc[-1]["open"]
    last_low = df.iloc[-1]["low"]
    last_high = df.iloc[-1]["high"]
    s1 = df.iloc[-1]["pp_s1"]
    r1 = df.iloc[-1]["pp_r1"]
    
    if pd.isna(s1) or pd.isna(r1): return 0
    
    # LONG: Low touched S1 but closed above it (reversal from S1)
    if direction == "LONG" and last_low <= s1 and last_close > s1: return 1
    # SHORT: High touched R1 but closed below it (reversal from R1)
    if direction == "SHORT" and last_high >= r1 and last_close < r1: return 1
    
    # Fallback to general price position if strict bounce doesn't occur
    if direction == "LONG" and last_close > df.iloc[-1]["pp_p"]: return 1
    if direction == "SHORT" and last_close < df.iloc[-1]["pp_p"]: return 1
    
    return 0

def compute_mfi(df, period=14):
    """Compute Money Flow Index."""
    mfi_res = ta.mfi(df["high"], df["low"], df["close"], df["volume"], length=period)
    if mfi_res is not None and not mfi_res.empty:
        if isinstance(mfi_res, pd.DataFrame):
            col = [c for c in mfi_res.columns if c.startswith("MFI")][0]
            df["mfi"] = mfi_res[col]
        else:
            df["mfi"] = mfi_res
    return df

def check_mfi(df, direction):
    """Check MFI for oversold/overbought conditions."""
    if "mfi" not in df.columns: return 0
    last_mfi = df.iloc[-1]["mfi"]
    if pd.isna(last_mfi): return 0
    
    if direction == "LONG" and last_mfi < 20: return 1
    if direction == "SHORT" and last_mfi > 80: return 1
    return 0

def compute_dpo(df, period=20):
    """Compute Detrended Price Oscillator."""
    # Close - SMA(20) shifted back by (period/2 + 1)
    # We will use pandas_ta standard DPO
    dpo_res = ta.dpo(df["close"], length=period)
    if dpo_res is not None and not dpo_res.empty:
        if isinstance(dpo_res, pd.DataFrame):
            col = [c for c in dpo_res.columns if c.startswith("DPO")][0]
            df["dpo_pct"] = (dpo_res[col] / df["close"]) * 100
        else:
            df["dpo_pct"] = (dpo_res / df["close"]) * 100
    return df

def check_dpo(df, direction):
    """Check DPO percentage."""
    if "dpo_pct" not in df.columns: return 0
    last_dpo = df.iloc[-1]["dpo_pct"]
    if pd.isna(last_dpo): return 0
    
    if direction == "LONG" and last_dpo < -1.0: return 1
    if direction == "SHORT" and last_dpo > 1.0: return 1
    return 0

def check_institutional_volume(df, lookback=20):
    """Check if current volume is significantly higher than average (Institutional Buying/Selling)."""
    if "volume" not in df.columns or len(df) < lookback: return 0
    
    last_vol = df.iloc[-1]["volume"]
    avg_vol = df["volume"].rolling(lookback).mean().iloc[-1]
    
    if pd.isna(last_vol) or pd.isna(avg_vol) or avg_vol == 0: return 0
    
    return 1 if last_vol > avg_vol * 2.0 else 0


