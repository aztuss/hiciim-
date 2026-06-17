"""
filters/stocks.py — Stocks specific filters such as earnings and market cap.
"""

import logging

logger = logging.getLogger(__name__)

def check_stock_filters(symbol):
    """
    Check if a stock passes fundamental filters (Earnings, Liquidity).
    Currently implemented as a mock/placeholder until API keys (e.g. Finnhub/Alpha Vantage) are provided.
    
    Args:
        symbol (str): The stock symbol (e.g., 'AAPL')
        
    Returns:
        bool: True if stock passes filters, False otherwise
    """
    
    # 1. Earnings Filter Placeholder
    # TODO: Implement API check here to skip trading if earnings are within 24-48 hours.
    # if has_upcoming_earnings(symbol):
    #     logger.warning(f"Skipping {symbol} due to upcoming earnings.")
    #     return False
        
    # 2. Micro-liquidity / Market Cap Filter Placeholder
    # TODO: Implement API check to skip stocks with Market Cap < $2B or Avg Vol < 1M.
    # if not is_liquid_stock(symbol):
    #     logger.warning(f"Skipping {symbol} due to low liquidity/market cap.")
    #     return False
        
    return True
