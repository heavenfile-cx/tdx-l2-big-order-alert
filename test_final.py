import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== 模拟 get_active_ticks 逻辑 ===")

test_cases = [
    {"name": "case1-价格=买1", "Now": "10.93", "Buyp": ["10.93"], "Buyv": ["5128"], "Sellp": ["10.94"], "Sellv": ["3554"]},
    {"name": "case2-价格>卖1", "Now": "10.95", "Buyp": ["10.93"], "Buyv": ["5128"], "Sellp": ["10.94"], "Sellv": ["3554"]},
    {"name": "case3-价格<买1", "Now": "10.90", "Buyp": ["10.93"], "Buyv": ["5128"], "Sellp": ["10.94"], "Sellv": ["3554"]},
    {"name": "case4-数据为空", "Now": "10.93", "Buyp": ["0.00"], "Buyv": ["0"], "Sellp": ["0.00"], "Sellv": ["0"]},
]

for tc in test_cases:
    snapshot = tc
    now_price = float(snapshot.get("Now", 0)) if snapshot.get("Now") else 0
    buy_list = snapshot.get("Buyp", [])
    sell_list = snapshot.get("Sellp", [])
    buy_vol_list = snapshot.get("Buyv", [])
    sell_vol_list = snapshot.get("Sellv", [])
    
    buy_vol = int(buy_vol_list[0]) if buy_vol_list and str(buy_vol_list[0]).isdigit() else 0
    sell_vol = int(sell_vol_list[0]) if sell_vol_list and str(sell_vol_list[0]).isdigit() else 0
    
    bid1 = float(buy_list[0]) if buy_list and buy_list[0] else 0
    ask1 = float(sell_list[0]) if sell_list and sell_list[0] else 0
    
    print(f"\n{tc['name']}: now={now_price}, bid={bid1}, ask={ask1}, buyv={buy_vol}, sellv={sell_vol}")
    
    result = []
    if now_price >= ask1 and ask1 > 0:
        result = [{"tick": {"price": now_price, "volume": sell_vol, "turnover": now_price * sell_vol, "direction": 1}}]
        print(f"  >>> 主动买入: amount={now_price * sell_vol}")
    elif now_price <= bid1 and bid1 > 0:
        result = [{"tick": {"price": now_price, "volume": buy_vol, "turnover": now_price * buy_vol, "direction": 2}}]
        print(f"  >>> 主动卖出: amount={now_price * buy_vol}")
    else:
        print(f"  >>> 中性，无触发")
    
    if result:
        amount = result[0]["tick"]["turnover"]
        if amount >= 5000000:
            print(f"  >>> ALERT! amount={amount} >= 5000000")
        else:
            print(f"  >>> 无ALERT, amount={amount} < 5000000")
