# -*- coding: utf-8 -*-
"""
通达信L2数据服务 - 直接写文件版
"""
import time
import json
import socket
import threading
from pytdx.hq import TdxHq_API
import os

PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709
SOCKET_PORT = 5001

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
os.makedirs(DATA_DIR, exist_ok=True)

l2_data_cache = {}
tdx_api = None
tdx_connected = False

def connect_tdx():
    global tdx_api, tdx_connected
    import socket as socket_module
    socket_module.setdefaulttimeout(10)
    tdx_api = TdxHq_API(auto_retry=True, raise_exception=False)
    try:
        result = tdx_api.connect(PYTDX_SERVER, PYTDX_PORT)
        if result:
            tdx_connected = True
            print(f"[pytdx] 连接成功")
            return True
    except:
        pass
    tdx_connected = False
    return False

def save_to_file(code, data):
    try:
        filepath = os.path.join(DATA_DIR, f"{code}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except:
        pass

def save_all_data():
    try:
        all_data = {}
        for code, item in l2_data_cache.items():
            all_data[code] = item["data"]
        filepath = os.path.join(DATA_DIR, "all_l2.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False)
    except:
        pass

def socket_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", SOCKET_PORT))
    server.listen(5)
    print(f"[Socket] 服务启动: 端口 {SOCKET_PORT}")
    print(f"[文件] 数据目录: {DATA_DIR}")
    
    while True:
        try:
            client, addr = server.accept()
            data = client.recv(8192)
            if data:
                try:
                    l2_data = json.loads(data.decode("utf-8"))
                    code = l2_data.get("code", "unknown")
                    l2_data_cache[code] = {"data": l2_data, "timestamp": time.time()}
                    save_to_file(code, l2_data)
                    save_all_data()
                except:
                    pass
            client.close()
        except:
            time.sleep(1)

def get_quote_from_pytds(code):
    if not tdx_connected or tdx_api is None:
        return None
    try:
        quotes = tdx_api.get_security_quotes([(0, code)])
        if quotes:
            q = quotes[0]
            return {"code": code, "price": q.get("price", 0), "name": q.get("name", ""),
                    "open": q.get("open", 0), "high": q.get("high", 0), "low": q.get("low", 0),
                    "vol": q.get("vol", 0), "amount": q.get("amount", 0)}
    except:
        pass
    return None

def save_quote_file(code):
    quote = get_quote_from_pytds(code)
    if quote:
        filepath = os.path.join(DATA_DIR, f"{code}_quote.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(quote, f, ensure_ascii=False, indent=2)

def save_all_quotes():
    codes = list(l2_data_cache.keys())
    all_quotes = {}
    for code in codes:
        quote = get_quote_from_pytds(code)
        if quote:
            all_quotes[code] = quote
            save_quote_file(code)
    if all_quotes:
        filepath = os.path.join(DATA_DIR, "all_quotes.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(all_quotes, f, ensure_ascii=False)

def loop_save():
    while True:
        try:
            save_all_quotes()
        except:
            pass
        time.sleep(1)

if __name__ == "__main__":
    print("=" * 60)
    print("通达信L2数据服务 (文件版)")
    print("=" * 60)
    
    threading.Thread(target=socket_server, daemon=True).start()
    threading.Thread(target=loop_save, daemon=True).start()
    connect_tdx()
    
    print(f"\n数据目录: {DATA_DIR}")
    print(f"Socket: 端口 {SOCKET_PORT}")
    print("=" * 60)
    
    while True:
        time.sleep(10)
