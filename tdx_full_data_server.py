# -*- coding: utf-8 -*-
"""
通达信 L2 数据整合服务
双源整合：
1. 通达信本地导出的 L2 数据（十档、逐笔）
2. pytdx 普通行情（7709端口）
"""
import os
import time
import json
import socket
import threading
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
l2_cache = {}

def connect_tdx():
    """连接通达信普通行情服务器"""
    global tdx_api, tdx_connected
    
    socket.setdefaulttimeout(10)
    tdx_api = TdxHq_API(auto_retry=True, raise_exception=False)
    
    try:
        result = tdx_api.connect(PYTDX_SERVER, PYTDX_PORT)
        if result:
            tdx_connected = True
            print(f"✅ pytdx 连接成功: {PYTDX_SERVER}:{PYTDX_PORT}")
            return True
    except Exception as e:
        print(f"❌ pytdx 连接失败: {e}")
    
    tdx_connected = False
    return False

def read_l2_quote_csv(code):
    """读取L2十档行情CSV文件"""
    file_path = os.path.join(L2_DATA_PATH, f"l2_quote_{code}.csv")
    
    if not os.path.exists(file_path):
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        if len(lines) < 2:
            return None
        
        data = {"type": "l2_quote", "code": code, "source": "tdx_export"}
        
        headers = lines[0].strip().split(',')
        values = lines[-1].strip().split(',')
        header_map = {h: i for i, h in enumerate(headers)}
        
        for h, i in header_map.items():
            if i >= len(values):
                continue
            v = values[i].strip()
            data[h] = v
        
        return data
        
    except Exception as e:
        print(f"读取L2数据失败: {e}")
        return None

def read_tick_data_csv(code, limit=10):
    """读取逐笔成交CSV文件"""
    file_path = os.path.join(L2_DATA_PATH, f"tick_data_{code}.csv")
    
    if not os.path.exists(file_path):
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        if len(lines) < 2:
            return None
        
        data = []
        for line in lines[-limit-1:-1]:
            if line.strip():
                parts = line.strip().split(',')
                if len(parts) >= 4:
                    data.append({
                        "time": parts[0],
                        "price": parts[1],
                        "volume": parts[2],
                        "direction": parts[3] if len(parts) > 3 else ""
                    })
        
        return {"type": "tick_data", "code": code, "data": data}
        
    except Exception as e:
        return None

def get_quote_from_pytds(code):
    """从pytdx获取普通行情"""
    if not tdx_connected or tdx_api is None:
        return None
    
    try:
        quotes = tdx_api.get_security_quotes([(0, code)])
        if quotes and len(quotes) > 0:
            q = quotes[0]
            return {
                "type": "quote",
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
        print(f"pytdx获取行情失败: {e}")
    
    return None

def get_full_data(code):
    """获取完整数据：L2 + 普通行情"""
    result = {
        "code": code,
        "timestamp": time.time(),
        "data": {}
    }
    
    # 1. L2 十档行情
    l2_quote = read_l2_quote_csv(code)
    if l2_quote:
        result["data"]["l2_quote"] = l2_quote
    
    # 2. L2 逐笔成交
    tick_data = read_tick_data_csv(code)
    if tick_data:
        result["data"]["tick_data"] = tick_data
    
    # 3. 普通行情（从pytdx）
    quote = get_quote_from_pytds(code)
    if quote:
        result["data"]["quote"] = quote
    
    return result

@app.route('/api/health')
def health():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "tdx_connected": tdx_connected,
        "pytdx_server": f"{PYTDX_SERVER}:{PYTDX_PORT}"
    })

@app.route('/api/quote/<code>')
def get_quote(code):
    """获取完整行情数据"""
    data = get_full_data(code)
    return jsonify(data)

@app.route('/api/l2/<code>')
def get_l2_only(code):
    """仅获取L2数据"""
    result = {"code": code}
    
    l2_quote = read_l2_quote_csv(code)
    if l2_quote:
        result["l2_quote"] = l2_quote
    
    tick_data = read_tick_data_csv(code)
    if tick_data:
        result["tick_data"] = tick_data
    
    return jsonify(result)

@app.route('/api/quote_simple/<code>')
def get_quote_simple(code):
    """仅获取普通行情"""
    quote = get_quote_from_pytds(code)
    if quote:
        return jsonify(quote)
    return jsonify({"error": "获取失败", "code": code})

@app.route('/api/stocks')
def get_stocks():
    """获取股票列表"""
    if not tdx_connected:
        return jsonify({"error": "未连接pytdx"})
    
    try:
        stocks = tdx_api.get_security_list(0, 0)
        return jsonify({"count": len(stocks), "stocks": stocks[:100]})
    except Exception as e:
        return jsonify({"error": str(e)})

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
    print("通达信 L2 数据整合服务")
    print("=" * 60)
    
    # 连接pytdx
    connect_tdx()
    
    # 启动心跳线程
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    # 启动Flask服务
    print(f"\n服务启动: http://localhost:5000")
    print(f"API示例:")
    print(f"  健康检查: http://localhost:5000/api/health")
    print(f"  完整数据: http://localhost:5000/api/quote/000001")
    print(f"  L2数据:   http://localhost:5000/api/l2/000001")
    print(f"  普通行情: http://localhost:5000/api/quote_simple/000001")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
