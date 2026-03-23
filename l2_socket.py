# 通达信TQ策略 - L2数据推送 (Socket版)
import time
import socket
import json
import os
import sys

sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

LOG_FILE = os.path.join(os.path.dirname(__file__), "l2_socket.log")

def log(msg):
    print(msg, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {msg}\n")
            f.flush()
    except:
        pass

STOCKS = ["000001.SZ"]
HOST = "127.0.0.1"
PORT = 5001

def to_float(val):
    try:
        return float(val) if val else 0
    except:
        return 0

def send(data):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((HOST, PORT))
        sock.sendall(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        sock.close()
        return True
    except Exception as e:
        log(f"发送异常: {e}")
        return False

log("=" * 50)
log("Socket版策略启动")
log(f"订阅股票: {STOCKS}")
log(f"推送地址: {HOST}:{PORT}")

try:
    from tqcenter import tq
    log("导入 tqcenter 成功")
    tq.initialize(__file__)
    log("TQ初始化成功")
    log("开始轮询...")
    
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
                        "amount": to_float(snapshot.get('Amount', 0)),
                        "bid1": to_float(snapshot.get('Buyp', [0])[0]),
                        "bid1_vol": to_float(snapshot.get('Buyv', [0])[0]),
                        "ask1": to_float(snapshot.get('Sellp', [0])[0]),
                        "ask1_vol": to_float(snapshot.get('Sellv', [0])[0]),
                    }
                    send(data)
                    log(f"推送成功: {code} 价格:{data['latest_price']}")
            except Exception as e:
                log(f"获取数据失败: {e}")
        time.sleep(1)
except Exception as e:
    log(f"错误: {e}")
