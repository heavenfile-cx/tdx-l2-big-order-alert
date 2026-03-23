import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== Testing FIXED get_active_ticks logic ===")

mock_snapshot = {
    'Now': '10.93', 
    'Buyp': ['10.93', '0.00', '0.00', '0.00', '0.00'], 
    'Buyv': ['5128', '0', '0', '0', '0'], 
    'Sellp': ['10.94', '0.00', '0.00', '0.00', '0.00'], 
    'Sellv': ['3554', '0', '0', '0', '0'],
}

now_price = float(mock_snapshot.get("Now", 0)) if mock_snapshot.get("Now") else 0
buy_list = mock_snapshot.get("Buyp", [])
sell_list = mock_snapshot.get("Sellp", [])
buy_vol_list = mock_snapshot.get("Buyv", [])
sell_vol_list = mock_snapshot.get("Sellv", [])

buy_vol = int(buy_vol_list[0]) if buy_vol_list and str(buy_vol_list[0]).isdigit() else 0
sell_vol = int(sell_vol_list[0]) if sell_vol_list and str(sell_vol_list[0]).isdigit() else 0

bid1 = float(buy_list[0]) if buy_list and buy_list[0] else 0
ask1 = float(sell_list[0]) if sell_list and sell_list[0] else 0

print(f"now={now_price}, bid={bid1}, ask={ask1}, buyv={buy_vol}, sellv={sell_vol}")

if now_price >= ask1 and ask1 > 0:
    print(f">>> 主动买入: price={now_price}, sellv={sell_vol}, amount={now_price * sell_vol}")
elif now_price <= bid1 and bid1 > 0:
    print(f">>> 主动卖出: price={now_price}, buyv={buy_vol}, amount={now_price * buy_vol}")
else:
    print(f">>> 中性价格，无主动成交")
