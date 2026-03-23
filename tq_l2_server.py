# -*- coding: utf-8 -*-
"""
天勤TQ策略数据推送服务
接收天勤SDK推送的L2数据，同时提供HTTP API供Trade CN调用
"""
import os
import time
import json
import socket
import threading
import requests
from flask import Flask, jsonify, request
from pytdx.hq import TdxHq_API

# 配置
L2_DATA_PATH = r"D:\tdx_l2_data"
PYTDX_SERVER = "124.71.187.122"
PYTDX_PORT = 7709

app = Flask(__name__)

# 全局变量
tdx_api = None
tdx_connected = False
tq_l2_cache = {}  # 存储天勤推送的L2数据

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
        quotes = tdx_api.get_security_quotes([(0, code)])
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
                "change_pct": q.get("change_pct", 0)
            }
    except Exception as e:
        print(f"[pytdx] 获取行情失败: {e}")
    
    return None

# ==================== 天勤数据接收接口 ====================

@app.route('/receive_l2_data', methods=['POST'])
def receive_l2_data():
    """接收天勤推送的L2数据"""
    try:
        data = request.get_json()
        
        if data and "code" in data:
            code = data["code"]
            tq_l2_cache[code] = {
                "data": data,
                "timestamp": time.time()
            }
            print(f"[TQ接收] {code} - 价格: {data.get('latest_price', 'N/A')}")
        
        return jsonify({"status": "ok"})
    except Exception as e:
        print(f"[TQ接收] 错误: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/tq_data/<code>')
def get_tq_data(code):
    """获取天勤L2数据"""
    if code in tq_l2_cache:
        return jsonify(tq_l2_cache[code]["data"])
    return jsonify({"error": "无数据", "code": code})

# ==================== 普通行情接口 ====================

@app.route('/api/health')
def health():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "tdx_connected": tdx_connected,
        "pytdx_server": f"{PYTDX_SERVER}:{PYTDX_PORT}",
        "tq_data_count": len(tq_l2_cache)
    })

@app.route('/api/quote/<code>')
def get_quote(code):
    """获取完整数据（天勤L2 + pytdx普通行情）"""
    result = {
        "code": code,
        "timestamp": time.time()
    }
    
    # 1. 天勤L2数据
    if code in tq_l2_cache:
        result["tq_l2"] = tq_l2_cache[code]["data"]
    
    # 2. pytdx普通行情
    quote = get_quote_from_pytds(code)
    if quote:
        result["quote"] = quote
    
    return jsonify(result)

@app.route('/api/quote_simple/<code>')
def get_quote_simple(code):
    """仅获取pytdx普通行情"""
    quote = get_quote_from_pytds(code)
    if quote:
        return jsonify(quote)
    return jsonify({"error": "获取失败", "code": code})

@app.route('/api/l2/<code>')
def get_l2_only(code):
    """仅获取天勤L2数据"""
    if code in tq_l2_cache:
        return jsonify(tq_l2_cache[code]["data"])
    return jsonify({"error": "暂无L2数据", "code": code})

def keep_alive():
    """保持pytdx连接活跃"""
    global tdx_connected
    
    while True:
        time.sleep(30)
        if tdx_connected:
            try:
                tdx_api.get_security_quotes([(0, "000001")])
                print("  [pytdx心跳] 连接正常")
            except:
                print("  [pytdx心跳] 连接断开，尝试重连...")
                tdx_connected = False
                connect_tdx()

if __name__ == "__main__":
    print("=" * 60)
    print("天勤TQ + 通达信 数据整合服务")
    print("=" * 60)
    
    # 连接pytdx
    connect_tdx()
    
    # 启动心跳线程
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    # 启动Flask服务
    print(f"\n服务已启动: http://localhost:5000")
    print(f"\n可用API:")
    print(f"  [TQ推送] POST /receive_l2_data    - 天勤推送数据")
    print(f"  [查询]    GET  /api/tq_data/<code> - 查询天勤L2数据")
    print(f"  [查询]    GET  /api/quote/<code>   - 完整数据(L2+行情)")
    print(f"  [查询]    GET  /api/quote_simple/<code> - 仅普通行情")
    print(f"  [查询]    GET  /api/health         - 健康检查")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
