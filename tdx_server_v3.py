# -*- coding: utf-8 -*-
"""
通达信数据整合服务 v3 - 增强日志版
"""
import os
import time
import json
import socket
import threading
from flask import Flask, jsonify, request
from pytdx.hq import TdxHq_API
import logging

# 配置
PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709
SOCKET_PORT = 5000

app = Flask(__name__)

# 全局变量
tdx_api = None
tdx_connected = False
l2_data_cache = {}
connection_log = []

# ==================== Socket 服务器 ====================
def socket_server():
    global l2_data_cache, connection_log
    
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.settimeout(1.0)  # 设置超时以便检查日志
    
    try:
        server_socket.bind(("0.0.0.0", SOCKET_PORT))
        server_socket.listen(5)
        print(f"[Socket] 服务已启动: 端口 {SOCKET_PORT}")
    except Exception as e:
        print(f"[Socket] 启动失败: {e}")
        return
    
    while True:
        try:
            try:
                client_socket, address = server_socket.accept()
                connection_log.append(f"{time.strftime('%H:%M:%S')} - 收到连接: {address}")
                print(f"[Socket] 收到连接: {address}")
            except socket.timeout:
                continue
            
            # 接收数据
            data = b""
            try:
                client_socket.settimeout(2.0)
                while True:
                    chunk = client_socket.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                    # 简单判断 JSON 是否结束
                    if data.endswith(b'}') or b'\n' in data:
                        break
            except socket.timeout:
                pass
            
            if data:
                try:
                    l2_data = json.loads(data.decode("utf-8"))
                    code = l2_data.get("code", "unknown")
                    l2_data_cache[code] = {
                        "data": l2_data,
                        "timestamp": time.time()
                    }
                    print(f"[Socket] 收到数据: {code}, 类型: {l2_data.get('type', 'unknown')}")
                except json.JSONDecodeError as e:
                    print(f"[Socket] JSON解析错误: {e}, 数据: {data[:100]}")
            
            client_socket.close()
            
        except Exception as e:
            print(f"[Socket] 错误: {e}")
            time.sleep(1)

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
        "pytdx_server": f"{PYTDX_SERVER}:{PYTDX_PORT}",
        "socket_port": SOCKET_PORT,
        "l2_data_count": len(l2_data_cache),
        "recent_connections": connection_log[-10:]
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
    print("通达信数据整合服务 v3 (增强日志版)")
    print("=" * 60)
    
    socket_thread = threading.Thread(target=socket_server, daemon=True)
    socket_thread.start()
    
    connect_tdx()
    
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    print(f"\n服务已启动:")
    print(f"  Socket: 端口 {SOCKET_PORT}")
    print(f"  HTTP:   http://localhost:5000")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
