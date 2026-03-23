# -*- coding: utf-8 -*-
"""
通达信数据整合服务 v4 - HTTP接收版
使用 HTTP POST 接收数据，避免端口冲突
"""
import os
import time
import json
import threading
import socket
from flask import Flask, jsonify, request
from pytdx.hq import TdxHq_API

# 配置
PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709

app = Flask(__name__)

# 全局变量
tdx_api = None
tdx_connected = False
l2_data_cache = {}

# ==================== HTTP 接收 ====================
@app.route('/receive_l2_data', methods=['POST'])
def receive_l2_data():
    """接收通达信 TQ 策略推送的 L2 数据"""
    try:
        data = request.get_json()
        if data and "code" in data:
            code = data["code"]
            l2_data_cache[code] = {
                "data": data,
                "timestamp": time.time()
            }
            print(f"[HTTP] 收到 {code} 数据, 类型: {data.get('type', 'unknown')}")
        return jsonify({"status": "ok"})
    except Exception as e:
        print(f"[HTTP] 错误: {e}")
        return jsonify({"error": str(e)}), 500

# ==================== pytdx ====================
def connect_tdx():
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
                "update_time": time.strftime("%H:%M:%S")
            }
    except:
        pass
    return None

# ==================== API 接口 ====================
@app.route('/api/health')
def health():
    return jsonify({
        "status": "ok",
        "tdx_connected": tdx_connected,
        "l2_data_count": len(l2_data_cache)
    })

@app.route('/api/quote/<code>')
def get_quote(code):
    result = {"code": code, "timestamp": time.time()}
    if code in l2_data_cache:
        result["l2"] = l2_data_cache[code]["data"]
    quote = get_quote_from_pytds(code)
    if quote:
        result["quote"] = quote
    return jsonify(result)

@app.route('/api/l2/<code>')
def get_l2(code):
    if code in l2_data_cache:
        return jsonify(l2_data_cache[code]["data"])
    return jsonify({"error": "暂无L2数据", "code": code})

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
    print("通达信数据整合服务 v4 (HTTP接收版)")
    print("=" * 60)
    
    connect_tdx()
    
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    print(f"\n服务已启动:")
    print(f"  HTTP 接收: http://localhost:5000/receive_l2_data")
    print(f"  HTTP API:  http://localhost:5000")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
