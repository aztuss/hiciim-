import os
import sys
import logging

sys.path.insert(0, os.path.dirname(__file__))
from broker.capital_api import CapitalAPI

logging.basicConfig(level=logging.INFO)

api = CapitalAPI()
if api.create_session():
    print("\n--- ACCOUNT INFO ---")
    info = api.get_account_info()
    print(info)
    
    print("\n--- OPEN POSITIONS ---")
    positions = api.get_open_positions()
    print(f"Total positions: {len(positions)}")
    for p in positions:
        print(p)
else:
    print("Failed to authenticate.")
