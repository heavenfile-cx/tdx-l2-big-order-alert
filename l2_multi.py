# 通达信TQ策略 - 多股票L2数据推送 (Socket版)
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

LOG_FILE = os.path.join(os.path.dirname(__file__), "l2_multi.log")

def log(msg):
    print(msg, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {msg}\n")
            f.flush()
    except:
        pass

# 测试多只股票
STOCKS = [
    "000001.SZ", "000002.SZ", "000004.SZ", "000005.SZ", "000006.SZ",
    "000007.SZ", "000008.SZ", "000009.SZ", "000010.SZ", "000011.SZ",
    "000012.SZ", "000014.SZ", "000016.SZ", "000017.SZ", "000018.SZ",
    "000019.SZ", "000020.SZ", "000021.SZ", "000022.SZ", "000023.SZ",
    "000025.SZ", "000026.SZ", "000027.SZ", "000028.SZ", "000029.SZ",
    "000030.SZ", "000031.SZ", "000032.SZ", "000033.SZ", "000034.SZ",
    "000035.SZ", "000036.SZ", "000037.SZ", "000038.SZ", "000039.SZ",
    "000040.SZ", "000042.SZ", "000043.SZ", "000045.SZ", "000046.SZ",
    "000048.SZ", "000049.SZ", "000050.SZ", "000055.SZ", "000056.SZ",
    "000058.SZ", "000059.SZ", "000060.SZ", "000061.SZ", "000062.SZ"
]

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
log(f"多股票版策略启动: {len(STOCKS)}只股票")
log(f"推送地址: {HOST}:{PORT}")

try:
    from tqcenter import tq
    log("导入 tqcenter 成功")
    tq.initialize(__file__)
    log("TQ初始化成功")
    log("开始轮询...")
    
    while True:
        start_time = time.time()
        success_count = 0
        
        for code in STOCKS:
            try:
                snapshot = tq.get_market_snapshot(code)
                
                if snapshot:
                    data = {
                        "type": "quote",
                        "code": code,
                        "time": time.strftime("%H:%M:%S"),
                        "latest_price": to_float(snapshot.get('Now', 0)),
                        "volume": to_float(snapshot.get('Volume', 0)),
                    }
                    send(data)
                    success_count += 1
            except Exception as e:
                pass
        
        log(f"推送完成: {success_count}/{len(STOCKS)} 只, 耗时: {time.time()-start_time:.2f}秒")
        time.sleep(1)
        
except Exception as e:
    log(f"错误: {e}")
