# -*- coding: utf-8 -*-
"""
通达信数据整合服务 - 支持HTTP和Socket双接收
"""
import time
import json
import socket
import threading
from flask import Flask, jsonify, request
from pytdx.hq import TdxHq_API

PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709
HTTP_PORT = 5000
SOCKET_PORT = 5001

app = Flask(__name__)
tdx_api = None
tdx_connected = False
l2_data_cache = {}

# ==================== Socket 服务器 ====================
def socket_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", SOCKET_PORT))
    server.listen(5)
    print(f"[Socket] 服务启动: 端口 {SOCKET_PORT}")
    
    while True:
        try:
            client, addr = server.accept()
            data = client.recv(4096)
            if data:
                try:
                    l2_data = json.loads(data.decode("utf-8"))
                    code = l2_data.get("code", "unknown")
                    l2_data_cache[code] = {"data": l2_data, "timestamp": time.time()}
                    print(f"[Socket] 收到 {code}")
                except:
                    pass
            client.close()
        except:
            time.sleep(1)

# ==================== HTTP 接收 ====================
@app.route('/receive_l2_data', methods=['POST'])
def receive_l2_data():
    try:
        data = request.get_json()
        if data and "code" in data:
            code = data["code"]
            l2_data_cache[code] = {"data": data, "timestamp": time.time()}
            print(f"[HTTP] 收到 {code}")
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==================== pytdx ====================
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

# ==================== API ====================
@app.route('/api/health')
def health():
    return jsonify({"status": "ok", "tdx_connected": tdx_connected, "l2_count": len(l2_data_cache)})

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
    return jsonify({"error": "暂无数据", "code": code})

if __name__ == "__main__":
    print("=" * 60)
    print("通达信数据服务 (HTTP + Socket 双接收)")
    print("=" * 60)
    
    threading.Thread(target=socket_server, daemon=True).start()
    connect_tdx()
    
    print(f"\n服务启动:")
    print(f"  HTTP接收: http://localhost:{HTTP_PORT}/receive_l2_data")
    print(f"  Socket:   端口 {SOCKET_PORT}")
    print(f"  HTTP API: http://localhost:{HTTP_PORT}")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=HTTP_PORT, debug=False)
