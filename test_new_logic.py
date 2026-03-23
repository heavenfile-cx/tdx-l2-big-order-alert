import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== 测试新逻辑 ===")

test_cases = [
    {"name": "价格>=卖1", "Now": "10.95", "Buyp": ["10.93"], "Buyv": ["5128"], "Sellp": ["10.94"], "Sellv": ["3554"]},
    {"name": "价格<=买1", "Now": "10.90", "Buyp": ["10.93"], "Buyv": ["5128"], "Sellp": ["10.94"], "Sellv": ["3554"]},
    {"name": "买量>卖量*3", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["15000"], "Sellp": ["10.94"], "Sellv": ["3000"]},
    {"name": "卖量>买量*3", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["3000"], "Sellp": ["10.94"], "Sellv": ["15000"]},
    {"name": "均衡不触发", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["5000"], "Sellp": ["10.94"], "Sellv": ["4000"]},
]

for tc in test_cases:
    snapshot = tc
    now_price = float(snapshot.get("Now", 0)) if snapshot.get("Now") else 0
    buy_list = snapshot.get("Buyp", [])
    sell_list = snapshot.get("Sellp", [])
    buy_vol_list = snapshot.get("Buyv", [])
    sell_vol_list = snapshot.get("Sellv", [])
    
    if not now_price:
        print(f"{tc['name']}: 无价格")
        continue
    
    buy_vol = int(buy_vol_list[0]) if buy_vol_list and str(buy_vol_list[0]).isdigit() else 0
    sell_vol = int(sell_vol_list[0]) if sell_vol_list and str(sell_vol_list[0]).isdigit() else 0
    
    bid1 = float(buy_list[0]) if buy_list and buy_list[0] else 0
    ask1 = float(sell_list[0]) if sell_list and sell_list[0] else 0
    
    direction = 0
    active_vol = 0
    
    if now_price >= ask1 and ask1 > 0:
        direction = 1
        active_vol = sell_vol
    elif now_price <= bid1 and bid1 > 0:
        direction = 2
        active_vol = buy_vol
    elif buy_vol > sell_vol * 3:
        direction = 2
        active_vol = buy_vol
    elif sell_vol > buy_vol * 3:
        direction = 1
        active_vol = sell_vol
    
    if direction == 0 or active_vol <= 0:
        print(f"{tc['name']}: 无触发")
        continue
    
    amount = now_price * active_vol
    print(f"{tc['name']}: direction={direction}, vol={active_vol}, amount={amount:.0f}")
    
    if amount >= 5000000:
        print(f"  >>> ALERT!")
    else:
        print(f"  无ALERT (阈值500万)")
