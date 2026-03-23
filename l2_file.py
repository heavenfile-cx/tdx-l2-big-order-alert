# 通达信TQ策略 - 直接写文件版（最快）
import time
import json
import os
import sys

sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

# 数据目录
DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
os.makedirs(DATA_DIR, exist_ok=True)

STOCKS = ["000001.SZ"]

def to_float(val):
    try:
        return float(val) if val else 0
    except:
        return 0

def save_data(code, data):
    try:
        filepath = os.path.join(DATA_DIR, f"{code}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:
        print(f"保存失败: {e}")

print("=" * 50)
print(f"直接写文件版策略启动")
print(f"数据目录: {DATA_DIR}")

try:
    from tqcenter import tq
    print("导入 tqcenter 成功")
    tq.initialize(__file__)
    print("TQ初始化成功")
    print("开始轮询...")
    
    while True:
        for code in STOCKS:
            try:
                snapshot = tq.get_market_snapshot(code)
                
                if snapshot:
                    data = {
                        "type": "quote",
                        "code": code,
                        "time": time.strftime("%H:%M:%S"),
                        "latest_price": to_float(snapshot.get('Now', 0)),
                        "open": to_float(snapshot.get('Open', 0)),
                        "high": to_float(snapshot.get('Max', 0)),
                        "low": to_float(snapshot.get('Min', 0)),
                        "volume": to_float(snapshot.get('Volume', 0)),
                        "bid1": to_float(snapshot.get('Buyp', [0])[0]),
                        "bid1_vol": to_float(snapshot.get('Buyv', [0])[0]),
                        "ask1": to_float(snapshot.get('Sellp', [0])[0]),
                        "ask1_vol": to_float(snapshot.get('Sellv', [0])[0]),
                    }
                    save_data(code, data)
                    print(f"保存成功: {code} 价格:{data['latest_price']}")
            except Exception as e:
                print(f"获取数据失败: {e}")
        time.sleep(1)
except Exception as e:
    print(f"错误: {e}")
