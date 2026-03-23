# DDYJ Monitor - Big Order Detection Strategy
import time
import json
import os
import sys
import io
import datetime
import signal
import atexit

running = True

def signal_handler(signum, frame):
    global running
    log(f"Received signal {signum}, shutting down...")
    running = False

def cleanup():
    log("Cleaning up and exiting...")

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)
atexit.register(cleanup)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import tdx
except:
    tdx = None

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
TDX_DIR = r"D:\new_tdx64\T0002"
CONFIG_FILE = os.path.join(DATA_DIR, "ddyj_monitor.json")
LOG_FILE = os.path.join(DATA_DIR, "ddyj_monitor.log")

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/28c4cf2b-9e4e-4093-a06e-42f5bed113e4"

def send_feishu(msg):
    try:
        import urllib.request
        import json
        
        data = {
            "msg_type": "text",
            "content": {"text": msg}
        }
        
        req = urllib.request.Request(
            FEISHU_WEBHOOK,
            data=json.dumps(data).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req, timeout=5) as response:
            result = json.loads(response.read().decode('utf-8'))
            if result.get('code') == 0:
                log(f"Feishu sent: {msg[:50]}")
            else:
                log(f"Feishu error: {result}")
    except Exception as e:
        log(f"Feishu send failed: {e}")

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except:
        pass

def load_config():
    json_file = os.path.join(DATA_DIR, "ddyj_monitor.json")
    if os.path.exists(json_file):
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            log(f"Config loaded from JSON: {json.dumps(data)}")
            return data
        except Exception as e:
            log(f"JSON config load error: {e}")
    
    txt_file = os.path.join(DATA_DIR, "ddyj_config.txt")
    config = {"监控板块": [], "买入阈值": {"成交额": 5000000, "成交量": 3000}, "卖出阈值": {"成交额": 5000000, "成交量": 3000}, "冷却分钟": 5}
    try:
        with open(txt_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    config["监控板块"].append(line)
        log(f"Config loaded from TXT: {len(config['监控板块'])} sectors")
        return config
    except Exception as e:
        log(f"TXT config load error: {e}")
        return config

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
                if stock_code.startswith('6'):
                    stocks.append(f"{stock_code}.SH")
                else:
                    stocks.append(f"{stock_code}.SZ")
            log(f"自选股: {len(stocks)}只")
        except Exception as e:
            log(f"解析自选股失败: {e}")
    else:
        log(f"自选股文件不存在: {zxg_file}")
    
    return stocks

def get_block_stocks_from_file(block_name):
    stocks = []
    block_dir = os.path.join(TDX_DIR, "T0002", "blocknew")
    
    if not os.path.exists(block_dir):
        return stocks
    
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    if not os.path.exists(blk_path):
        for f in os.listdir(block_dir):
            if f.endswith('.blk') and block_name in f:
                blk_path = os.path.join(block_dir, f)
                break
        else:
            return stocks
    
    if os.path.exists(blk_path):
        try:
            with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
            
            # 尝试换行或逗号分隔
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
                if stock_code.startswith('6'):
                    stocks.append(f"{stock_code}.SH")
                else:
                    stocks.append(f"{stock_code}.SZ")
        except:
            pass
    
    return stocks

def get_sector_stocks(sector_expr):
    from tqcenter import tq
    tq.initialize(__file__)
    
    stocks = []
    
    # First try to read from file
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
        stocks = tq.get_stock_list_in_sector(sector_expr, block_type=11) or []
        if not stocks:
            stocks = tq.get_stock_list_in_sector(sector_expr, block_type=12) or []
    
    log(f"Sector [{sector_expr}]: {len(stocks)} stocks")
    return stocks

def send_alert(code, alert_type, price, volume, amount, count):
    # 格式化金额
    if amount >= 10000:
        amount_str = f"{int(amount/10000)}万"
    else:
        amount_str = f"{int(volume)}手"
    
    msg = f"ALERT: {alert_type} {code} Price:{price} Vol:{volume} Amount:{amount} Count:{count}"
    log(msg)
    print(f"\n{'='*50}")
    print(f"  {alert_type} Alert!")
    print(f"  Stock: {code}")
    print(f"  Price: {price}")
    print(f"  Volume: {volume}")
    print(f"  Amount: {amount}")
    print(f"  Continuous: {count} times")
    print(f"  Time: {time.strftime('%H:%M:%S')}")
    print(f"{'='*50}\n", flush=True)
    
    # 发送到通达信策略信号窗口
    try:
        from tqcenter import tq
        tq.initialize(__file__)
        
        now = datetime.datetime.now()
        time_str_full = now.strftime('%Y%m%d%H%M%S')
        time_str = now.strftime('%H:%M')
        
        bs_flag = "1" if "BUY" in alert_type else "2"
        warn_type = "1" if "BUY" in alert_type else "2"
        
        result = tq.send_warn(
            stock_list=[code],
            time_list=[time_str_full],
            price_list=[str(price)],
            close_list=[str(price)],
            volum_list=["0"],
            bs_flag_list=[bs_flag],
            warn_type_list=[warn_type],
            reason_list=["买" if "BUY" in alert_type else "卖"],
            count=1
        )
        log(f"Signal sent to TDX: {result}")
        
        # 发送飞书通知
        signal_cn = "买" if "BUY" in alert_type else "卖"
        stock_name = code.split('.')[0]
        try:
            info = tq.get_stock_info(code)
            if info and 'Name' in info:
                stock_name = info['Name']
            elif info and 'name' in info:
                stock_name = info['name']
        except Exception as e:
            pass
        feishu_msg = f"{stock_name} {time_str} {signal_cn}"
        global feishu_sent_count
        if feishu_sent_count < FEISHU_LIMIT:
            send_feishu(feishu_msg)
            feishu_sent_count += 1
    except Exception as e:
        log(f"Failed to send signal: {e}")

def check_time_valid():
    now = datetime.datetime.now()
    hour = now.hour
    minute = now.minute
    
    if hour == 9 and minute < 35:
        return False
    if hour == 11 and minute >= 30 and hour < 13:
        return False
    if hour < 9 or hour > 14:
        return False
    if hour == 14 and minute >= 57:
        return False
    
    return True
    
    return True
  
log("=" * 60)
log("DDYJ Monitor Started")
log(f"Data Dir: {DATA_DIR}")

config = load_config()
sector_list = config.get("monitor_sectors", config.get("监控板块", []))
log(f"Config loaded: {len(sector_list)} sectors")

buy_amount = config.get("buy_threshold", {}).get("amount", config.get("买入阈值", {}).get("成交额", 5000000))
buy_volume = config.get("buy_threshold", {}).get("volume", config.get("买入阈值", {}).get("成交量", 3000))
sell_amount = config.get("sell_threshold", {}).get("amount", config.get("卖出阈值", {}).get("成交额", 5000000))
sell_volume = config.get("sell_threshold", {}).get("volume", config.get("卖出阈值", {}).get("成交量", 3000))
cooldown = config.get("cooldown_minutes", config.get("冷却分钟", 5))

log(f"Buy threshold: amount>={buy_amount} or volume>={buy_volume}")
log(f"Sell threshold: amount>={sell_amount} or volume>={sell_volume}")
log(f"Cooldown: {cooldown} minutes")

# 先获取自选股
all_stocks = get_tdx_stocks()

# 从配置加载监控板块
sector_list = config.get("monitor_sectors", config.get("监控板块", []))

for sector_expr in sector_list:
    log(f"Loading stocks from: {sector_expr}")
    stocks = get_sector_stocks(sector_expr)
    all_stocks.extend(stocks)

all_stocks = list(set(all_stocks))
log(f"Total unique stocks to monitor: {len(all_stocks)}")

if len(all_stocks) == 0:
    log("WARNING: No stocks loaded!")

cooldown_until = {}

class TradeRecorder:
    def __init__(self):
        self.buy_sequence = []
        self.sell_sequence = []
    
    def add_buy(self, price, volume, amount):
        if self.sell_sequence:
            self.reset_sell()
        self.buy_sequence.append({'price': price, 'volume': volume, 'amount': amount})
    
    def add_sell(self, price, volume, amount):
        if self.buy_sequence:
            self.reset_buy()
        self.sell_sequence.append({'price': price, 'volume': volume, 'amount': amount})
    
    def reset_buy(self):
        self.buy_sequence = []
    
    def reset_sell(self):
        self.sell_sequence = []
    
    def check_buy_sequence(self, current_price):
        if not self.buy_sequence:
            return False, 0, 0, 0
        
        valid_records = []
        check_price = current_price
        
        for r in self.buy_sequence:
            if r['price'] >= check_price:
                valid_records.append(r)
                check_price = r['price']
            else:
                break
        
        total_vol = sum(r['volume'] for r in valid_records)
        total_amt = sum(r['amount'] for r in valid_records)
        
        if total_vol >= buy_volume or total_amt >= buy_amount:
            return True, len(valid_records), total_vol, total_amt
        
        return False, 0, 0, 0
    
    def check_sell_sequence(self, current_price):
        if not self.sell_sequence:
            return False, 0, 0, 0
        
        valid_records = []
        check_price = current_price
        
        for r in self.sell_sequence:
            if r['price'] <= check_price:
                valid_records.append(r)
                check_price = r['price']
            else:
                break
        
        total_vol = sum(r['volume'] for r in valid_records)
        total_amt = sum(r['amount'] for r in valid_records)
        
        if total_vol >= sell_volume or total_amt >= sell_amount:
            return True, len(valid_records), total_vol, total_amt
        
        return False, 0, 0, 0

trade_recorders = {}

FEISHU_LIMIT = 10
feishu_sent_count = 0

try:
    from tqcenter import tq
    log("TQ import success")
    tq.initialize(__file__)
    log("TQ initialized successfully")
    log("Start monitoring...")
    
    while True:
        if not running:
            log("Stopping monitor...")
            break
        
        if not check_time_valid():
            log("Not in trading time, waiting...")
            time.sleep(60)
            continue
        
        now = time.time()
        
        for code in all_stocks:
            if code in cooldown_until:
                if now < cooldown_until[code]:
                    continue
                else:
                    del cooldown_until[code]
                    if code in trade_recorders:
                        del trade_recorders[code]
            
            try:
                snapshot = tq.get_market_snapshot(code)
                
                if not snapshot:
                    continue
                
                current_price = float(snapshot.get('Now', 0) or 0)
                current_vol = float(snapshot.get('Volume', 0) or 0)
                current_amount = float(snapshot.get('Amount', 0) or 0)
                
                if current_price == 0:
                    continue
                
                buy_buyp = snapshot.get('Buyp', [])
                sell_sellp = snapshot.get('Sellp', [])
                
                buy_price = float(buy_buyp[0]) if buy_buyp else 0
                sell_price = float(sell_sellp[0]) if sell_sellp else 0
                
                buy_vol = float(snapshot.get('Buyv', [0])[0]) if snapshot.get('Buyv') else 0
                sell_vol = float(snapshot.get('Sellv', [0])[0]) if snapshot.get('Sellv') else 0
                
                if code not in trade_recorders:
                    trade_recorders[code] = TradeRecorder()
                
                recorder = trade_recorders[code]
                
                is_buy = (buy_price >= current_price * 0.999) and (current_amount >= buy_amount)
                is_sell = (sell_price <= current_price * 1.001) and (current_amount >= sell_amount)
                
                if is_buy:
                    # 满足条件立即触发，进入冷却
                    send_alert(code, "BIG BUY", current_price, current_vol, current_amount, 1)
                    cooldown_until[code] = now + cooldown * 60
                    log(f"ALERT TRIGGERED: BIG BUY {code}")
                            
                elif is_sell:
                    # 满足条件立即触发，进入冷却
                    send_alert(code, "BIG SELL", current_price, current_vol, current_amount, 1)
                    cooldown_until[code] = now + cooldown * 60
                    log(f"ALERT TRIGGERED: BIG SELL {code}")
                    
            except Exception as e:
                log(f"Error processing {code}: {e}")
        
        if int(time.time()) % 30 == 0:
            log(f"Monitoring {len(all_stocks)} stocks, cooldown: {len(cooldown_until)}")
        
        time.sleep(1)
        
except Exception as e:
    log(f"Error: {e}")
    import traceback
    traceback.print_exc()
