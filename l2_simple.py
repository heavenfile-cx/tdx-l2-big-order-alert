# 通达信TQ策略 - L2数据推送 (简化版)
import time
import socket
import json

# 日志
print("策略启动...")

# 配置
STOCKS = ["000001.SZ"]
HOST = "127.0.0.1"
PORT = 5000

def send(data):
    try:
        s = socket.socket()
        s.connect((HOST, PORT))
        s.send(json.dumps(data).encode())
        s.close()
        return True
    except Exception as e:
        print(f"发送失败: {e}")
        return False

def initialize(c):
    print("初始化...")
    for code in STOCKS:
        c.subscribe(code, "quote")
    print(f"已订阅 {STOCKS}")

def handle_quote(c, q):
    data = {"type": "quote", "code": q.code, "price": q.last_price}
    send(data)
