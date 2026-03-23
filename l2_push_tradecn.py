# 通达信TQ策略：提取L2数据推送到Trade CN
import os
import sys
from datetime import datetime
import io
import json
import socket

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

LOG_FILE = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\l2_push.log"

def log(msg):
    try:
        f = open(LOG_FILE, "a", encoding="utf-8")
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
        f.close()
    except:
        pass

log("===== L2 Push Strategy Loading =====")

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
STOCK_LIST_FILE = os.path.join(DATA_DIR, "stock_list.json")

def load_stock_list():
    try:
        log(f"Loading stock list from: {STOCK_LIST_FILE}")
        if os.path.exists(STOCK_LIST_FILE):
            with open(STOCK_LIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                stocks = data.get("stocks", ["000001.SZ"])
                log(f"Loaded {len(stocks)} stocks")
                return stocks
    except Exception as e:
        log(f"Load error: {e}")
    return ["000001.SZ"]

TARGET_STOCKS = load_stock_list()
log(f"Target stocks: {len(TARGET_STOCKS)}")

TRADE_CN_IP = "127.0.0.1"
TRADE_CN_PORT = 5000

def send_to_tradecn(data):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((TRADE_CN_IP, TRADE_CN_PORT))
        sock.sendall(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        sock.close()
    except:
        pass

def initialize(context):
    log("===== initialize called =====")
    for code in TARGET_STOCKS:
        context.subscribe(code, "quote")
        context.subscribe(code, "tick")
    log(f"已订阅股票：{len(TARGET_STOCKS)} 只")

def handle_quote(context, quote):
    if quote.code not in TARGET_STOCKS:
        return
    
    l2_data = {
        "type": "quote",
        "code": quote.code,
        "time": quote.time.strftime("%H:%M:%S"),
        "last_price": quote.last_price,
        "volume": quote.volume,
        "amount": quote.amount,
    }
    send_to_tradecn(l2_data)

def handle_tick(context, tick):
    if tick.code not in TARGET_STOCKS:
        return
    
    l2_data = {
        "type": "tick",
        "code": tick.code,
        "time": tick.time.strftime("%H:%M:%S.%f")[:-3],
        "price": tick.price,
        "volume": tick.volume,
        "turnover": tick.turnover,
        "side": "买" if tick.direction == 1 else "卖" if tick.direction == 2 else "中性"
    }
    send_to_tradecn(l2_data)
