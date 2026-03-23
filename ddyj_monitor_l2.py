# DDYJ Monitor - L2 Real-time Tick Version (Combined)
import time
import json
import os
import sys
import io
import socket
import datetime
import signal
import requests
import re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

running = True

def signal_handler(signum, frame):
    global running
    log(f"Received signal {signum}, shutting down...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
TDX_DIR = r"D:\new_tdx64\T0002"
CONFIG_FILE = os.path.join(DATA_DIR, "ddyj_monitor.json")
CONFIG_TXT = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"
LOG_FILE = os.path.join(DATA_DIR, "ddyj_monitor_l2.log")
LOCK_FILE = os.path.join(DATA_DIR, "ddyj_monitor.lock")

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/28c4cf2b-9e4e-4093-a06e-42f5bed113e4"

buy_amount = 5000000
buy_volume = 10000
sell_amount = 5000000
sell_volume = 10000
cooldown_seconds = 60
FEISHU_LIMIT = 10
POLL_INTERVAL = 0.1

cooldown_stocks = {}
last_volumes = {}
feishu_sent_count = 0
tick_count = 0

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_data_helper import TDXDataHelper

data_helper = None

def log(msg):
    try:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except:
        pass

def load_config():
    global buy_amount, buy_volume, sell_amount, sell_volume, cooldown_seconds
    global TARGET_STOCKS
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                buy_amount = config.get("buy_threshold", {}).get("amount", 5000000)
                buy_volume = config.get("buy_threshold", {}).get("volume", 10000)
                sell_amount = config.get("sell_threshold", {}).get("amount", 5000000)
                sell_volume = config.get("sell_threshold", {}).get("volume", 10000)
                cooldown_seconds = config.get("cooldown_minutes", 1) * 60
                log(f"Config loaded: buy>={buy_amount}, sell>={sell_amount}")
        
        if os.path.exists(CONFIG_TXT):
            with open(CONFIG_TXT, 'r', encoding='utf-8', errors='ignore') as f:
                lines = [line.strip() for line in f.readlines()]
            
            sectors = []
            for line in lines:
                if not line or line.startswith('#'):
                    continue
                if line not in ['策略自选', '持仓']:
                    sectors.append(line)
            
            all_stocks = set()
            
            if '策略自选' in lines:
                zxg_stocks = get_tdx_stocks()
                all_stocks.update(zxg_stocks)
                log(f"Added {len(zxg_stocks)} stocks from 自选股")
            
            if '持仓' in lines:
                cc_stocks = get_sector_stocks('CC')
                all_stocks.update(cc_stocks)
                log(f"Added {len(cc_stocks)} stocks from 持仓")
            
            for sector in sectors:
                sector_stocks = get_sector_stocks(sector)
                all_stocks.update(sector_stocks)
            
            TARGET_STOCKS = list(all_stocks)
            log(f"Total monitoring: {len(TARGET_STOCKS)} stocks")
            
    except Exception as e:
        log(f"Config load error: {e}")
        TARGET_STOCKS = get_tdx_stocks()

TARGET_STOCKS = []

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

def get_sector_stocks(sector_expr):
    from tqcenter import tq
    
    stocks = []
    
    file_stocks = get_block_stocks_from_file(sector_expr)
    if file_stocks:
        log(f"Sector [{sector_expr}]: {len(file_stocks)} stocks (from file)")
        return file_stocks
    
    if 'and' in sector_expr.lower():
        parts = [p.strip() for p in sector_expr.split('and')]
        if len(parts) >= 2:
            set_result = None
            for part in parts:
                part_stocks = set(get_block_stocks_from_file(part))
                if not part_stocks:
                    part_stocks = set(tq.get_stock_list_in_sector(part, block_type=11) or [])
                if not part_stocks:
                    part_stocks = set(tq.get_stock_list_in_sector(part, block_type=12) or [])
                if set_result is None:
                    set_result = part_stocks
                else:
                    set_result &= part_stocks
            stocks = list(set_result) if set_result else []
    else:
        stocks = get_block_stocks_from_file(sector_expr)
        if not stocks:
            stocks = tq.get_stock_list_in_sector(sector_expr, block_type=11) or []
        if not stocks:
            stocks = tq.get_stock_list_in_sector(sector_expr, block_type=12) or []
    
    log(f"Sector [{sector_expr}]: {len(stocks)} stocks")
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

def get_active_ticks(code, tq, helper):
    """从历史逐笔数据还原主动买卖方向"""
    try:
        ticks = tq.get_history_ticks(code, count=10)
        if not ticks:
            return []
        
        snapshot = tq.get_market_snapshot(code)
        if not snapshot:
            return []
        
        is_valid, msg = helper.is_valid_stock(snapshot)
        if not is_valid:
            return []
        
        is_valid, msg = helper.validate_price(snapshot, code)
        if not is_valid:
            log(f"Price validation failed {code}: {msg}")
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
            
            full_data = {
                "code": code,
                "last_price": snapshot.get("last_price", 0),
                "open": snapshot.get("open", 0),
                "high": snapshot.get("high", 0),
                "low": snapshot.get("low", 0),
                "volume": snapshot.get("volume", 0),
                "amount": snapshot.get("amount", 0),
                "avg_price": snapshot.get("avg_price", 0),
                "up_limit": snapshot.get("up_limit", 0),
                "down_limit": snapshot.get("down_limit", 0),
                "bid_price1": snapshot.get("bid_price1", 0),
                "bid_volume1": snapshot.get("bid_volume1", 0),
                "bid_price2": snapshot.get("bid_price2", 0),
                "bid_volume2": snapshot.get("bid_volume2", 0),
                "bid_price3": snapshot.get("bid_price3", 0),
                "bid_volume3": snapshot.get("bid_volume3", 0),
                "bid_price4": snapshot.get("bid_price4", 0),
                "bid_volume4": snapshot.get("bid_volume4", 0),
                "bid_price5": snapshot.get("bid_price5", 0),
                "bid_volume5": snapshot.get("bid_volume5", 0),
                "bid_price6": snapshot.get("bid_price6", 0),
                "bid_volume6": snapshot.get("bid_volume6", 0),
                "bid_price7": snapshot.get("bid_price7", 0),
                "bid_volume7": snapshot.get("bid_volume7", 0),
                "bid_price8": snapshot.get("bid_price8", 0),
                "bid_volume8": snapshot.get("bid_volume8", 0),
                "bid_price9": snapshot.get("bid_price9", 0),
                "bid_volume9": snapshot.get("bid_volume9", 0),
                "bid_price10": snapshot.get("bid_price10", 0),
                "bid_volume10": snapshot.get("bid_volume10", 0),
                "ask_price1": snapshot.get("ask_price1", 0),
                "ask_volume1": snapshot.get("ask_volume1", 0),
                "ask_price2": snapshot.get("ask_price2", 0),
                "ask_volume2": snapshot.get("ask_volume2", 0),
                "ask_price3": snapshot.get("ask_price3", 0),
                "ask_volume3": snapshot.get("ask_volume3", 0),
                "ask_price4": snapshot.get("ask_price4", 0),
                "ask_volume4": snapshot.get("ask_volume4", 0),
                "ask_price5": snapshot.get("ask_price5", 0),
                "ask_volume5": snapshot.get("ask_volume5", 0),
                "ask_price6": snapshot.get("ask_price6", 0),
                "ask_volume6": snapshot.get("ask_volume6", 0),
                "ask_price7": snapshot.get("ask_price7", 0),
                "ask_volume7": snapshot.get("ask_volume7", 0),
                "ask_price8": snapshot.get("ask_price8", 0),
                "ask_volume8": snapshot.get("ask_volume8", 0),
                "ask_price9": snapshot.get("ask_price9", 0),
                "ask_volume9": snapshot.get("ask_volume9", 0),
                "ask_price10": snapshot.get("ask_price10", 0),
                "ask_volume10": snapshot.get("ask_volume10", 0),
            }
            
            active_ticks.append({
                "tick": {
                    "price": tick.price,
                    "volume": tick.volume,
                    "turnover": tick.turnover,
                    "direction": direction
                },
                "snapshot": full_data
            })
        
        return active_ticks
        
    except Exception as e:
        log(f"Get active ticks error {code}: {e}")
        return []

def send_feishu(msg):
    try:
        data = {"msg_type": "text", "content": {"text": msg}}
        requests.post(FEISHU_WEBHOOK, json=data, timeout=5)
    except Exception as e:
        log(f"Feishu error: {e}")

def send_alert(code, alert_type, price, volume, amount, stock_name="", update_time=""):
    global cooldown_stocks, feishu_sent_count, TEST_MODE
    
    if TEST_MODE:
        log(f"Skipping alert in TEST_MODE: {code} {alert_type} {amount}")
        return
    
    now = time.time()
    if code in cooldown_stocks and now < cooldown_stocks[code]:
        return
    
    if amount >= 10000:
        amount_str = f"{int(amount/10000)}万"
    else:
        amount_str = f"{int(volume)}手"
    
    direction_cn = "买入" if alert_type == "BIG BUY" else "卖出"
    msg = f"ALERT: {alert_type} {code} {stock_name} {update_time} {direction_cn} {price} {amount_str}"
    log(msg)
    print(f"\n{'='*50}")
    print(f"  {alert_type} Alert!")
    print(f"  Code: {code}")
    print(f"  Name: {stock_name}")
    print(f"  Time: {update_time}")
    print(f"  Direction: {direction_cn}")
    print(f"  Price: {price}")
    print(f"  Amount: {amount_str}")
    print(f"{'='*50}\n", flush=True)
    
    if feishu_sent_count < FEISHU_LIMIT:
        send_feishu(msg)
        log(f"Feishu sent: {msg}")
        feishu_sent_count += 1
    
    cooldown_stocks[code] = now + cooldown_seconds
    log(f"ALERT TRIGGERED: {alert_type} {code}")

def check_time_valid():
    return True

def cleanup_old_processes():
    """清理旧的ddyj_monitor进程"""
    try:
        import psutil
        current_pid = os.getpid()
        
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['name'] and proc.info['name'].lower() == 'python.exe':
                    cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                    pid = proc.info['pid']
                    
                    if pid == current_pid:
                        continue
                    
                    if 'ddyj_monitor' in cmdline:
                        log(f"[CLEANUP] 终止旧进程: PID={pid}")
                        proc.kill()
            except:
                pass
        
        time.sleep(1)
    except:
        pass
    return 0

import random

def generate_simulated_tick(code):
    """生成模拟Tick数据"""
    direction = random.choice([1, 2])
    price = random.uniform(10, 100)
    volume = random.randint(50000, 600000)
    
    return {
        "tick": {
            "price": round(price, 2),
            "volume": volume,
            "turnover": round(price * volume, 2),
            "direction": direction
        },
        "snapshot": {
            "code": code,
            "last_price": round(price, 2),
            "volume": volume * 10,
            "ask_price1": round(price * 1.001, 2),
            "bid_price1": round(price * 0.999, 2),
        }
    }

TEST_MODE = True

# 启动时检查锁文件
def check_lock():
    import psutil
    current_pid = os.getpid()
    
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            if content:
                match = re.search(r'PID=(\d+)', content)
                if match:
                    old_pid = int(match.group(1))
                    if old_pid == current_pid:
                        return True
                    try:
                        proc = psutil.Process(old_pid)
                        if proc.is_running():
                            log(f"[LOCK] 已有实例运行: {content}")
                            log("[LOCK] 退出")
                            sys.exit(0)
                    except:
                        pass
        except:
            pass
        try:
            os.remove(LOCK_FILE)
        except:
            pass
    
    with open(LOCK_FILE, 'w', encoding='utf-8') as f:
        f.write(f"DDYJ Monitor (PID={current_pid})")
    return True

check_lock()

try:
    log("=" * 60)
    log("DDYJ Monitor L2 Starting...")
    log("Loading config and stocks...")

    data_helper = TDXDataHelper({'poll_interval': POLL_INTERVAL})
    log("Data helper initialized")

    load_config()

    if len(TARGET_STOCKS) == 0:
        log("No stocks found, using default")
        TARGET_STOCKS = ["000001.SZ"]

    log("Initializing TQ...")
    from tqcenter import tq
    try:
        tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2.py"
        result = tq.initialize(tdx_plugin_path)
        log(f"TQ initialize result: {result}")
        log("TQ initialized")
        TEST_MODE = False
    except Exception as e:
        log(f"TQ init failed: {e}, using TEST_MODE")
        import traceback
        log(f"TQ init traceback: {traceback.format_exc()}")
        TEST_MODE = True

    log(f"Monitoring {len(TARGET_STOCKS)} stocks (polling {POLL_INTERVAL}s)")
    
    tq = None
    MAX_NO_DATA_COUNT = 10
    
    # ===== 按流程运行 =====
    # 1. 等待交易时间
    log("Waiting for trading time...")
    
    while running:
        # 检查交易时间
        if not check_time_valid():
            log("[WAIT] 非交易时段，等待...")
            time.sleep(60)
            continue
        
        # 2. 交易时间到了，初始化TQ
        log("[INIT] 交易时间到达，初始化TQ...")
        
        init_success = False
        for attempt in range(3):
            log(f"[INIT] 尝试 {attempt+1}/3...")
            try:
                from tqcenter import tq
                tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2.py"
                result = tq.initialize(tdx_plugin_path)
                if result:
                    log("[INIT] TQ初始化成功")
                    init_success = True
                    TEST_MODE = False
                    break
            except Exception as e:
                log(f"[INIT] 失败: {e}")
            
            log(f"[INIT] 失败，清理进程后重试...")
            cleanup_old_processes()
            time.sleep(2)
        
        if not init_success:
            log("[ALERT] TQ初始化失败，请检查通达信是否启动")
            time.sleep(30)
            continue
        
        # 3. 初始化成功，开始轮询
        log("[POLL] TQ初始化成功，开始轮询...")
        
        last_data_key = ""
        no_data_count = 0
        notify_user_flag = False
        
        while running:
            # 检查是否仍在交易时间
            if not check_time_valid():
                log("[INFO] 非交易时段，退出轮询")
                tq = None
                break
            
            time.sleep(POLL_INTERVAL)
            
            # 4. 轮询数据
            current_data_keys = []
            
            for code in TARGET_STOCKS:
                try:
                    snapshot = tq.get_market_snapshot(code)
                    if not snapshot:
                        continue
                    
                    price = snapshot.get("now", 0) or snapshot.get("last_price", 0)
                    vol = snapshot.get("vol", 0) or snapshot.get("volume", 0)
                    current_data_keys.append(f"{code}:{price}:{vol}")
                except:
                    pass
            
            # 检查数据是否变化
            current_data_key = "|".join(current_data_keys)
            
            if current_data_key != last_data_key and current_data_key:
                # 数据有变化
                last_data_key = current_data_key
                no_data_count = 0
            else:
                # 数据无变化
                no_data_count += 1
                
                # 连续10次（50秒）无变化，尝试重新初始化
                if no_data_count >= MAX_NO_DATA_COUNT:
                    log(f"[WARN] 数据无变化 {no_data_count} 次，尝试重新初始化TQ...")
                    
                    reinit_success = False
                    for attempt in range(3):
                        try:
                            from tqcenter import tq
                            tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2.py"
                            result = tq.initialize(tdx_plugin_path)
                            if result:
                                reinit_success = True
                                break
                        except:
                            pass
                        cleanup_old_processes()
                        time.sleep(1)
                    
                    if reinit_success:
                        log("[OK] TQ重新初始化成功")
                        no_data_count = 0
                    else:
                        if not notify_user_flag:
                            log("[ALERT] TQ重新初始化失败，请重启通达信")
                            notify_user_flag = True
                        time.sleep(30)
        
        # 退出内层循环，重新检查交易时间
    
    log("Monitor stopped.")
    try:
        os.remove(LOCK_FILE)
    except:
        pass

except Exception as e:
    log(f"Fatal error: {e}")
    import traceback
    traceback.print_exc()
