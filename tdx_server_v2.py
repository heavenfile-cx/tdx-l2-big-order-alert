# -*- coding: utf-8 -*-
"""
通达信数据整合服务 v2
功能：
1. pytdx 普通行情（7709端口）
2. 通达信本地导出的L2数据（如果有）
3. HTTP API 供 Trade CN 调用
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
        # 处理代码格式
        market = 0  # 深市
        if ".SH" in code.upper():
            market = 1
            code = code.replace(".SH", "").replace(".SH", "")
        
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
        print(f"[pytdx] 获取行情失败: {e}")
    
    return None

def read_l2_export_file(code):
    """读取通达信导出的L2数据文件"""
    # 尝试多种可能的文件名格式
    possible_files = [
        f"l2_full_data_{code}.csv",
        f"l2_quote_{code}.csv",
        f"l2_{code}.csv",
    ]
    
    for filename in possible_files:
        filepath = os.path.join(L2_DATA_PATH, filename)
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                if len(lines) >= 2:
                    # 返回最后一行（最新数据）
                    return {
                        "source": "tdx_export",
                        "file": filename,
                        "data": lines[-1].strip(),
                        "line_count": len(lines)
                    }
            except Exception as e:
                print(f"[L2导出] 读取失败: {e}")
    
    return None

# ==================== API 接口 ====================

@app.route('/api/health')
def health():
    """健康检查"""
    # 检查L2数据目录
    l2_files = []
    if os.path.exists(L2_DATA_PATH):
        l2_files = os.listdir(L2_DATA_PATH)
    
    return jsonify({
        "status": "ok",
        "tdx_connected": tdx_connected,
        "pytdx_server": f"{PYTDX_SERVER}:{PYTDX_PORT}",
        "l2_data_path": L2_DATA_PATH,
        "l2_files": l2_files[:10]  # 只返回前10个文件
    })

@app.route('/api/quote/<code>')
def get_quote(code):
    """获取完整数据"""
    result = {
        "code": code,
        "timestamp": time.time()
    }
    
    # 1. pytdx 普通行情
    quote = get_quote_from_pytds(code)
    if quote:
        result["quote"] = quote
    
    # 2. 通达信导出的L2数据（如果有）
    l2_data = read_l2_export_file(code)
    if l2_data:
        result["l2_export"] = l2_data
    
    return jsonify(result)

@app.route('/api/quote_simple/<code>')
def get_quote_simple(code):
    """仅获取pytdx普通行情"""
    quote = get_quote_from_pytds(code)
    if quote:
        return jsonify(quote)
    return jsonify({"error": "获取失败", "code": code, "tdx_connected": tdx_connected})

@app.route('/api/l2_export/<code>')
def get_l2_export(code):
    """获取通达信导出的L2数据"""
    l2_data = read_l2_export_file(code)
    if l2_data:
        return jsonify(l2_data)
    return jsonify({"error": "无L2导出数据", "code": code})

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
    print("通达信数据整合服务 v2")
    print("=" * 60)
    print(f"\nL2数据目录: {L2_DATA_PATH}")
    
    # 检查目录
    if not os.path.exists(L2_DATA_PATH):
        os.makedirs(L2_DATA_PATH)
        print(f"已创建目录: {L2_DATA_PATH}")
    else:
        files = os.listdir(L2_DATA_PATH)
        print(f"目录已有文件: {len(files)} 个")
    
    # 连接pytdx
    connect_tdx()
    
    # 启动心跳线程
    heartbeat_thread = threading.Thread(target=keep_alive, daemon=True)
    heartbeat_thread.start()
    
    # 启动Flask服务
    print(f"\n服务已启动: http://localhost:5000")
    print(f"\n可用API:")
    print(f"  GET /api/health              - 健康检查")
    print(f"  GET /api/quote/<code>       - 完整数据(L2+行情)")
    print(f"  GET /api/quote_simple/<code> - 仅普通行情")
    print(f"  GET /api/l2_export/<code>   - L2导出数据")
    print(f"  GET /api/stocks             - 股票列表")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
