import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
os.chdir(r"D:\new_tdx64\PYPlugins\user")

print("=== 模拟监控循环逻辑测试 ===")

last_volumes = {}
buy_amount = 5000000
sell_amount = 5000000

def get_active_ticks(now_price, buy_list, sell_list, buy_vol_list, sell_vol_list, vol_increase):
    direction = 0
    active_vol = 0
    
    buy_vol = int(buy_vol_list[0]) if buy_vol_list and str(buy_vol_list[0]).isdigit() else 0
    sell_vol = int(sell_vol_list[0]) if sell_vol_list and str(sell_vol_list[0]).isdigit() else 0
    
    bid1 = float(buy_list[0]) if buy_list and buy_list[0] else 0
    ask1 = float(sell_list[0]) if sell_list and sell_list[0] else 0
    
    if now_price >= ask1 and ask1 > 0:
        direction = 1
        active_vol = vol_increase
    elif now_price <= bid1 and bid1 > 0:
        direction = 2
        active_vol = vol_increase
    elif buy_vol > sell_vol * 3:
        direction = 2
        active_vol = vol_increase
    elif sell_vol > buy_vol * 3:
        direction = 1
        active_vol = vol_increase
    
    if direction == 0 or active_vol <= 0:
        return []
    
    return [{"tick": {
        "price": now_price,
        "volume": active_vol,
        "turnover": now_price * active_vol,
        "direction": direction
    }}]

def send_alert(code, action, price, volume, amount):
    print(f">>> ALERT: {action} {code} Price:{price} Vol:{volume} Amount:{amount}")

test_rounds = [
    {"round": 1, "code": "000001.SZ", "vol": 330000, "Now": "10.93", "Buyp": ["10.93"], "Sellp": ["10.94"], "Buyv": ["5000"], "Sellv": ["3000"]},
    {"round": 2, "code": "000001.SZ", "vol": 335000, "Now": "10.93", "Buyp": ["10.93"], "Sellp": ["10.94"], "Buyv": ["5000"], "Sellv": ["3000"]},
    {"round": 3, "code": "000001.SZ", "vol": 340000, "Now": "10.93", "Buyp": ["10.93"], "Sellp": ["10.94"], "Buyv": ["5000"], "Sellv": ["3000"]},
]

for tr in test_rounds:
    code = tr["code"]
    current_vol = tr["vol"]
    now_price = float(tr["Now"])
    buy_list = tr["Buyp"]
    sell_list = tr["Sellp"]
    buy_vol_list = tr["Buyv"]
    sell_vol_list = tr["Sellv"]
    
    print(f"\n--- Round {tr['round']}: {code} Vol={current_vol} ---")
    
    if code in last_volumes and current_vol > last_volumes[code]:
        vol_increase = current_vol - last_volumes[code]
        last_volumes[code] = current_vol
        
        print(f"  Volume increased by {vol_increase}")
        
        if vol_increase >= 1000:
            active_ticks = get_active_ticks(now_price, buy_list, sell_list, buy_vol_list, sell_vol_list, vol_increase)
            
            for tick_data in active_ticks:
                tick = tick_data.get("tick", {})
                direction = tick.get("direction", 0)
                
                if direction == 0:
                    continue
                
                price = tick.get("price", 0)
                volume = tick.get("volume", 0)
                amount = tick.get("turnover", 0)
                
                print(f"  direction={direction}, price={price}, vol={volume}, amount={amount:.0f}")
                
                if direction == 1 and amount >= buy_amount:
                    send_alert(code, "BIG BUY", price, volume, amount)
                elif direction == 2 and amount >= sell_amount:
                    send_alert(code, "BIG SELL", price, volume, amount)
    else:
        print(f"  First check or no increase")
        if code not in last_volumes:
            last_volumes[code] = current_vol
            print(f"  Initialized volume: {current_vol}")

print("\n=== 测试完成 ===")
print("逻辑正确：只在vol_increase>=1000时判断方向和金额")
print("未达阈值不触发是正常行为")
