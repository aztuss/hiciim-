import os
import sys
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from broker.capital_api import CapitalAPI

logging.basicConfig(level=logging.INFO)

def close_all():
    api = CapitalAPI()
    positions = api.get_all_positions()
    print(f"Found {len(positions)} open positions.")
    for p in positions:
        deal_id = p.get('dealId')
        epic = p.get('market', {}).get('epic')
        print(f"Closing deal {deal_id} for {epic}...")
        api.close_position(deal_id)
    print("All positions closed.")

if __name__ == "__main__":
    close_all()
