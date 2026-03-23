import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== Testing get_active_ticks logic with real data ===")

mock_snapshot = {
    'ItemNum': '1105', 'LastClose': '10.93', 'Open': '10.93', 'Max': '10.95', 'Min': '10.88', 
    'Now': '10.93', 'Volume': '288209', 'NowVol': '15', 'Amount': '31471.83',
    'Buyp': ['10.93', '0.00', '0.00', '0.00', '0.00'], 
    'Buyv': ['5128', '0', '0', '0', '0'], 
    'Sellp': ['10.94', '0.00', '0.00', '0.00', '0.00'], 
    'Sellv': ['3554', '0', '0', '0', '0'],
}

now_price = float(mock_snapshot.get("Now", 0)) if mock_snapshot.get("Now") else 0
buy_list = mock_snapshot.get("Buyp", [])
sell_list = mock_snapshot.get("Sellp", [])

print(f"now_price={now_price}")

if not now_price or not buy_list or not sell_list:
    print("ERROR: Invalid data")
    sys.exit(1)

bid1 = float(buy_list[0]) if buy_list[0] else 0
ask1 = float(sell_list[0]) if sell_list[0] else 0
buy_vol = int(buy_list[1]) if len(buy_list) > 1 and str(buy_list[1]).isdigit() else 0
sell_vol = int(sell_list[1]) if len(sell_list) > 1 and str(sell_list[1]).isdigit() else 0

print(f"bid1={bid1}, ask1={ask1}, buy_vol={buy_vol}, sell_vol={sell_vol}")

if now_price >= ask1 and ask1 > 0:
    print(f">>> 主动买入: price={now_price}, vol={sell_vol}, amount={now_price * sell_vol}")
elif now_price <= bid1 and bid1 > 0:
    print(f">>> 主动卖出: price={now_price}, vol={buy_vol}, amount={now_price * buy_vol}")
else:
    print(f"中性价格，不触发")

print("\n=== 问题分析 ===")
print(f"当前价={now_price}，卖1价={ask1}，买1价={bid1}")
print(f"如果now_price == ask1 (10.93 == 10.94? {now_price >= ask1})")
print(f"如果now_price == bid1 (10.93 == 10.93? {now_price <= bid1})")
print(f"结果：两者都不满足，所以不触发！")

print("\n=== 修复方案 ===")
print("逻辑应该改为：")
print("  - 如果now_price >= ask1: 主动买入（卖盘被吃掉）")
print("  - 如果now_price <= bid1: 主动卖出（买盘被吃掉）")
print("  - 如果bid1 < now_price < ask1: 中性")
print(f"当前: bid1={bid1}(买1) < now_price={now_price} < ask1={ask1}(卖1)")
print("这是正常状态，没有主动成交！")
