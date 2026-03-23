import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== Testing Volume parsing logic ===")

test_cases = [
    {"Volume": "35841", "expected": 35841},
    {"Volume": "36975", "expected": 36975},
    {"Volume": "245756", "expected": 245756},
    {"Volume": "19771", "expected": 19771},
    {"volume": "100", "expected": 100},
    {"Volume": 0, "expected": 0},
    {"Volume": None, "expected": 0},
]

for i, tc in enumerate(test_cases):
    volume_str = tc.get("Volume") or tc.get("volume", "0")
    try:
        current_vol = int(float(volume_str)) if volume_str else 0
    except:
        current_vol = 0
    
    status = "OK" if current_vol == tc["expected"] else f"FAIL (got {current_vol})"
    print(f"[{i+1}] Volume={tc.get('Volume')}, parsed={current_vol}, expected={tc['expected']} - {status}")

print("\n=== Testing data flow ===")

mock_snapshot = {
    'ItemNum': '569', 'LastClose': '7.17', 'Open': '7.17', 'Max': '7.20', 'Min': '7.11', 
    'Now': '7.17', 'Volume': '36975', 'NowVol': '1', 'Amount': '2643.56',
    'Buyp': ['7.16', '0.00', '0.00', '0.00', '0.00'], 
    'Buyv': ['888', '0', '0', '0', '0'], 
    'Sellp': ['7.17', '0.00', '0.00', '0.00', '0.00'], 
    'Sellv': ['173', '0', '0', '0', '0'],
}

volume_str = mock_snapshot.get("Volume") or mock_snapshot.get("volume", "0")
current_vol = int(float(volume_str)) if volume_str else 0

ask1_list = mock_snapshot.get("Sellp", [])
bid1_list = mock_snapshot.get("Buyp", [])
ask1 = float(ask1_list[0]) if ask1_list and ask1_list[0] else 0
bid1 = float(bid1_list[0]) if bid1_list and bid1_list[0] else 0

print(f"Snapshot Volume: {current_vol} (expected > 0)")
print(f"ask1 (Sellp[0]): {ask1}")
print(f"bid1 (Buyp[0]): {bid1}")
print(f"Should process: {current_vol > 0}")

print("\n=== Testing tick direction logic ===")
class MockTick:
    def __init__(self, price):
        self.price = price

tick = MockTick(7.17)
direction = 0
if ask1 > 0 and tick.price >= ask1:
    direction = 1
elif bid1 > 0 and tick.price <= bid1:
    direction = 2
print(f"Tick price: {tick.price}, ask1: {ask1}, bid1: {bid1}, direction: {direction}")

print("\n=== All tests completed ===")

print("\n=== Testing NEW get_active_ticks logic ===")

mock_snapshot = {
    'ItemNum': '569', 'LastClose': '7.17', 'Open': '7.17', 'Max': '7.20', 'Min': '7.11', 
    'Now': '7.17', 'Volume': '36975', 'NowVol': '1', 'Amount': '2643.56',
    'Buyp': ['7.16', '1000', '0', '0', '0'], 
    'Buyv': ['888', '0', '0', '0', '0'], 
    'Sellp': ['7.17', '2000', '0', '0', '0'], 
    'Sellv': ['173', '0', '0', '0', '0'],
}

now_price = float(mock_snapshot.get("Now", 0)) if mock_snapshot.get("Now") else 0
buy_list = mock_snapshot.get("Buyp", [])
sell_list = mock_snapshot.get("Sellp", [])

if now_price and buy_list and sell_list:
    bid1 = float(buy_list[0]) if buy_list[0] else 0
    ask1 = float(sell_list[0]) if sell_list[0] else 0
    
    print(f"now_price={now_price}, bid1={bid1}, ask1={ask1}")
    
    if now_price >= ask1 and ask1 > 0:
        sell_vol = 2000
        result = now_price * sell_vol
        print(f"判断为主动买入: price={now_price}, vol={sell_vol}, amount={result}")
    elif now_price <= bid1 and bid1 > 0:
        buy_vol = 1000
        result = now_price * buy_vol
        print(f"判断为主动卖出: price={now_price}, vol={buy_vol}, amount={result}")
    else:
        print(f"中性价格，不触发")

print("\n=== All tests done ===")
