import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== 测试Volume增量逻辑 ===")

test_cases = [
    {"name": "正常成交5000股", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["5000"], "Sellp": ["10.94"], "Sellv": ["3000"], "vol_inc": 5000},
    {"name": "大单50000股", "Now": "10.95", "Buyp": ["10.93"], "Buyv": ["5000"], "Sellp": ["10.94"], "Sellv": ["3000"], "vol_inc": 50000},
    {"name": "超大单500000股", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["5000"], "Sellp": ["10.94"], "Sellv": ["3000"], "vol_inc": 500000},
]

for tc in test_cases:
    now_price = float(tc.get("Now", 0))
    vol_inc = tc.get("vol_inc", 0)
    buy_list = tc.get("Buyp", [])
    sell_list = tc.get("Sellp", [])
    buy_vol_list = tc.get("Buyv", [])
    sell_vol_list = tc.get("Sellv", [])
    
    buy_vol = int(buy_vol_list[0]) if buy_vol_list and str(buy_vol_list[0]).isdigit() else 0
    sell_vol = int(sell_vol_list[0]) if sell_vol_list and str(sell_vol_list[0]).isdigit() else 0
    
    bid1 = float(buy_list[0]) if buy_list and buy_list[0] else 0
    ask1 = float(sell_list[0]) if sell_list and sell_list[0] else 0
    
    direction = 0
    active_vol = 0
    
    if now_price >= ask1 and ask1 > 0:
        direction = 1
        active_vol = vol_inc
    elif now_price <= bid1 and bid1 > 0:
        direction = 2
        active_vol = vol_inc
    elif buy_vol > sell_vol * 3:
        direction = 2
        active_vol = vol_inc
    elif sell_vol > buy_vol * 3:
        direction = 1
        active_vol = vol_inc
    
    if direction == 0 or active_vol <= 0:
        print(f"{tc['name']}: 无触发")
        continue
    
    amount = now_price * active_vol
    dir_name = "买入" if direction == 1 else "卖出"
    print(f"{tc['name']}: {dir_name}, vol={active_vol}, amount={amount:.0f}")
    
    if amount >= 5000000:
        print(f"  >>> ALERT!")
    else:
        print(f"  无ALERT")
