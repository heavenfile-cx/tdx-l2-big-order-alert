# -*- coding: utf-8 -*-
"""
模拟 TQ 策略推送数据测试
"""
import socket
import json
import time

HOST = "127.0.0.1"
PORT = 5000

# 模拟 TQ 策略推送的数据
test_data = {
    "type": "quote",
    "code": "000001.SZ",
    "time": time.strftime("%H:%M:%S"),
    "latest_price": 10.89,
    "open": 10.79,
    "high": 10.90,
    "low": 10.77,
    "volume": 720534,
    "amount": 781041024,
    "bid1": 10.88,
    "bid1_vol": 12345,
    "ask1": 10.89,
    "ask1_vol": 67890,
}

print("=" * 50)
print("模拟 TQ 策略推送数据")
print("=" * 50)
print(f"目标: {HOST}:{PORT}")
print(f"数据: {test_data}")
print()

try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    sock.connect((HOST, PORT))
    
    # 发送数据
    json_data = json.dumps(test_data, ensure_ascii=False)
    sock.sendall(json_data.encode("utf-8"))
    
    print(f"✅ 发送成功!")
    print(f"   发送字节数: {len(json_data)}")
    
    sock.close()
    
except Exception as e:
    print(f"❌ 发送失败: {e}")

print()
print("检查服务端是否收到数据...")
