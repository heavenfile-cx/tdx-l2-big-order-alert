# Dynamic Stock List L2 Data Pusher
import time
import json
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
STOCK_LIST_FILE = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\stock_list.json"
os.makedirs(DATA_DIR, exist_ok=True)

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def to_float(val):
    try:
        return float(val) if val else 0
    except:
        return 0

def load_stock_list():
    try:
        if os.path.exists(STOCK_LIST_FILE):
            with open(STOCK_LIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("stocks", ["000001.SZ"])
    except:
        pass
    return ["000001.SZ"]

def save_data(code, data):
    try:
        filepath = os.path.join(DATA_DIR, f"{code}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:
        log(f"Save error: {e}")

log("=" * 50)
log("L2 Dynamic Strategy Started")
log(f"Data Dir: {DATA_DIR}")
log(f"Stock List: {STOCK_LIST_FILE}")

stocks = load_stock_list()
log(f"Initial stocks: {len(stocks)}")

try:
    from tqcenter import tq
    log("TQ import success")
    tq.initialize(__file__)
    log("TQ initialized")
    log("Start polling...")
    
    while True:
        stocks = load_stock_list()
        
        for code in stocks:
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
            except Exception as e:
                log(f"Error {code}: {e}")
        
        if int(time.time()) % 10 == 0:
            log(f"Monitoring: {len(stocks)} stocks")
        
        time.sleep(1)
except Exception as e:
    log(f"Error: {e}")
