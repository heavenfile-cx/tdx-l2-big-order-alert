# 通达信L2数据统一服务（带模拟数据测试模式）
# 轮询获取数据并合成带主动买卖方向的逐笔数据，推送到5000端口
import time
import json
import os
import sys
import io
import socket
import signal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

running = True

def signal_handler(signum, frame):
    global running
    print(f"Received signal {signum}, shutting down...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
TDX_DIR = r"D:\new_tdx64\T0002"
STOCK_LIST_FILE = os.path.join(DATA_DIR, "stock_list.json")
CONFIG_TXT = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"
LOG_FILE = os.path.join(DATA_DIR, "l2_server.log")

SOCKET_PORT = 5000
POLL_INTERVAL = 0.3
TEST_MODE = True  # 模拟数据测试模式

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

def log(msg):
    try:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except:
        pass

def get_block_stocks_from_file(block_name):
    stocks = []
    block_dir = os.path.join(TDX_DIR, "blocknew")
    
    if not os.path.exists(block_dir):
        return stocks
    
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    if not os.path.exists(blk_path):
        return stocks
    
    if os.path.exists(blk_path):
        try:
            with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
            
            codes = []
            if '\n' in content:
                codes = [line.strip() for line in content.split('\n') if line.strip()]
            elif ',' in content:
                codes = [c.strip() for c in content.split(',') if c.strip()]
            else:
                codes = [content.strip()]
            
            for code in codes:
                if not code or len(code) < 6:
                    continue
                stock_code = code[:6]
                market = "SH" if stock_code.startswith("6") else "SZ"
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)
                    
        except Exception as e:
            log(f"Error reading block {block_name}: {e}")
    
    return stocks

def get_tdx_stocks():
    stocks = []
    
    zxg_file = os.path.join(TDX_DIR, "blocknew", "ZXG.blk")
    if os.path.exists(zxg_file):
        try:
            with open(zxg_file, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
            
            codes = []
            if '\n' in content:
                codes = [line.strip() for line in content.split('\n') if line.strip()]
            elif ',' in content:
                codes = [c.strip() for c in content.split(',') if c.strip()]
            else:
                codes = [content.strip()]
            
            for code in codes:
                if not code or len(code) < 6:
                    continue
                stock_code = code[:6]
                market = "SH" if stock_code.startswith("6") else "SZ"
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)
                    
        except Exception as e:
            log(f"Error reading ZXG: {e}")
    
    return stocks

def load_stocks():
    stocks = set()
    
    try:
        if os.path.exists(CONFIG_TXT):
            with open(CONFIG_TXT, 'r', encoding='utf-8', errors='ignore') as f:
                lines = [line.strip() for line in f.readlines()]
            
            sectors = []
            for line in lines:
                if not line or line.startswith('#'):
                    continue
                if line not in ['策略自选', '持仓']:
                    sectors.append(line)
            
            if '策略自选' in lines:
                zxg_stocks = get_tdx_stocks()
                stocks.update(zxg_stocks)
                log(f"Added {len(zxg_stocks)} stocks from 自选股")
            
            if '持仓' in lines:
                cc_stocks = get_block_stocks_from_file('CC')
                stocks.update(cc_stocks)
                log(f"Added {len(cc_stocks)} stocks from 持仓")
            
            for sector in sectors:
                sector_stocks = get_block_stocks_from_file(sector)
                stocks.update(sector_stocks)
                log(f"Added {len(sector_stocks)} stocks from {sector}")
    
    except Exception as e:
        log(f"Load stocks error: {e}")
    
    return list(stocks)

def get_active_ticks(code, tq):
    try:
        ticks = tq.get_history_ticks(code, count=10)
        if not ticks:
            return []
        
        snapshot = tq.get_market_snapshot(code)
        if not snapshot:
            return []
        
        active_ticks = []
        for tick in ticks:
            direction = 0
            
            ask1 = snapshot.get("ask_price1", 0)
            bid1 = snapshot.get("bid_price1", 0)
            
            if ask1 > 0 and tick.price >= ask1:
                direction = 1
            elif bid1 > 0 and tick.price <= bid1:
                direction = 2
            
            active_ticks.append({
                "code": code,
                "time": tick.time.strftime("%H:%M:%S.%f")[:-3] if hasattr(tick.time, 'strftime') else str(tick.time),
                "price": tick.price,
                "volume": tick.volume,
                "turnover": tick.turnover,
                "direction": direction,
                "side": "买" if direction == 1 else "卖" if direction == 2 else "中性"
            })
        
        return active_ticks
        
    except Exception as e:
        return []

def get_simulated_ticks():
    """生成模拟数据用于测试（满足大单条件 >=500万）"""
    stocks = ["000001.SZ", "600519.SH", "000858.SZ", "600000.SH"]
    ticks = []
    
    for code in stocks:
        direction = 1 if code != "600000.SH" else 2
        price = 10.0 if "SZ" in code else 1800.0
        volume = 500000 if "SZ" in code else 3000
        
        ticks.append({
            "code": code,
            "time": time.strftime("%H:%M:%S") + f".{int(time.time() * 1000) % 1000:03d}",
            "price": price,
            "volume": volume,
            "turnover": price * volume,
            "direction": direction,
            "side": "买" if direction == 1 else "卖"
        })
    
    return ticks

def broadcast_data(data, clients):
    msg = json.dumps(data, ensure_ascii=False) + "\n"
    msg_bytes = msg.encode("utf-8")
    
    dead_clients = []
    for client in clients:
        try:
            client.sendall(msg_bytes)
        except:
            dead_clients.append(client)
    
    for client in dead_clients:
        try:
            client.close()
        except:
            pass
        clients.remove(client)

log("=" * 60)
log("L2 Data Server Starting...")
log(f"Test mode: {TEST_MODE}")

if not TEST_MODE:
    log("Loading stock list...")
    TARGET_STOCKS = load_stocks()
    if len(TARGET_STOCKS) == 0:
        TARGET_STOCKS = ["000001.SZ"]
    log(f"Monitoring {len(TARGET_STOCKS)} stocks")
    
    log("Initializing TQ...")
    from tqcenter import tq
    tq.initialize(__file__)
    log("TQ initialized")

log(f"Starting socket server on port {SOCKET_PORT}...")

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind(("0.0.0.0", SOCKET_PORT))
server_socket.listen(5)
server_socket.settimeout(1.0)

log("Server started, waiting for connections...")

last_volumes = {}
clients = []
simulate_counter = 0

while running:
    try:
        try:
            client_socket, address = server_socket.accept()
            log(f"Client connected: {address}")
            client_socket.settimeout(30)
            clients.append(client_socket)
        except socket.timeout:
            pass
        
        time.sleep(POLL_INTERVAL)
        
        if TEST_MODE:
            simulate_counter += 1
            if simulate_counter >= 3:
                simulate_counter = 0
                simulated_ticks = get_simulated_ticks()
                for tick in simulated_ticks:
                    log(f"SIMULATED: {tick}")
                    broadcast_data(tick, clients)
        else:
            for code in TARGET_STOCKS:
                try:
                    snapshot = tq.get_market_snapshot(code)
                    if not snapshot:
                        continue
                    
                    current_vol = snapshot.get("volume", 0)
                    
                    if current_vol == 0:
                        continue
                    
                    if code in last_volumes and current_vol > last_volumes[code]:
                        last_volumes[code] = current_vol
                        
                        active_ticks = get_active_ticks(code, tq)
                        
                        for tick in active_ticks:
                            if tick["direction"] == 0:
                                continue
                            
                            broadcast_data(tick, clients)
                    
                    if code not in last_volumes:
                        last_volumes[code] = current_vol
                        
                except Exception as e:
                    pass
    
    except Exception as e:
        log(f"Error: {e}")
        time.sleep(1)

for client in clients:
    try:
        client.close()
    except:
        pass

server_socket.close()
log("Server stopped.")
