# -*- coding: utf-8 -*-
"""
通达信数据监控服务
功能：
1. 监控通达信客户端窗口，获取L2数据（通过剪贴板）
2. pytdx 普通行情
3. HTTP API 供 Trade CN 调用
"""
import os
import time
import json
import socket
import threading
import pyperclip
from flask import Flask, jsonify, request
from pytdx.hq import TdxHq_API

# 配置
PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709

app = Flask(__name__)

# 全局变量
tdx_api = None
tdx_connected = False
last_clipboard = ""
quote_cache = {}

def connect_tdx():
    """连接通达信普通行情服务器"""
    global tdx_api, tdx_connected
    socket.setdefaulttimeout(10)
    tdx_api = TdxHq_API(auto_retry=True, raise_exception=False)
    try:
        result = tdx_api.connect(PYTDX_SERVER, PYTDX_PORT)
        if result:
            tdx_connected = True
            print(f"[pytdx] 连接成功: {PYTDX_SERVER}:{PYTDX_PORT}")
            return True
    except Exception as e:
        print(f"[pytdx] 连接失败: {e}")
    tdx_connected = False
    return False

def get_quote_from_pytds(code):
    """从pytdx获取普通行情"""
    if not tdx_connected or tdx_api is None:
        return None
    try:
        market = 0
        quotes = tdx_api.get_security_quotes([(market, code)])
        if quotes and len(quotes) > 0:
            q = quotes[0]
            return {
                "code": code,
                "source": "pytdx",
                "name": q.get("name", ""),
                "price": q.get("price", 0),
                "open": q.get("open", 0),
                "high": q.get("high", 0),
                "low": q.get("low", 0),
                "vol": q.get("vol", 0),
                "amount": q.get("amount", 0),
                "change": q.get("change", 0),
                "change_pct": q.get("change_pct", 0),
                "update_time": time.strftime("%H:%M:%S")
            }
    except Exception as e:
        pass
    return None

# API 接口
@app.route('/api/health')
def health():
    return jsonify({
        "status": "ok",
        "tdx_connected": tdx_connected,
        "pytdx_server": f"{PYTDX_SERVER}:{PYTDX_PORT}"
    })

@app.route('/api/quote/<code>')
def get_quote(code):
    result = {"code": code, "timestamp": time.time()}
    quote = get_quote_from_pytds(code)
    if quote:
        result["quote"] = quote
    return jsonify(result)

@app.route('/api/quote_simple/<code>')
def get_quote_simple(code):
    quote = get_quote_from_pytds(code)
    if quote:
        return jsonify(quote)
    return jsonify({"error": "获取失败", "code": code})

def keep_alive():
    global tdx_connected
    while True:
        time.sleep(30)
        if tdx_connected:
            try:
                tdx_api.get_security_quotes([(0, "000001")])
            except:
                tdx_connected = False
                connect_tdx()

if __name__ == "__main__":
    print("=" * 60)
    print("通达信数据服务")
    print("=" * 60)
    
    connect_tdx()
    
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    print(f"\n服务启动: http://localhost:5000")
    print(f"API: /api/quote/<code> /api/quote_simple/<code> /api/health")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
