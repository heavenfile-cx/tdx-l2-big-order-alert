# 模拟L2数据测试脚本
# 向5000端口发送模拟大单数据
import socket
import json
import time

SERVER = "127.0.0.1"
PORT = 5000

def send_tick(code, direction, price, volume):
    current_time = time.strftime("%H:%M:%S") + ".{:03d}".format(int(time.time() * 1000) % 1000)
    
    data = {
        "code": code,
        "time": current_time,
        "price": price,
        "volume": volume,
        "turnover": price * volume,
        "direction": direction,
        "side": "买" if direction == 1 else "卖"
    }
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((SERVER, PORT))
        sock.sendall(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        sock.close()
        print(f"Sent: {data}")
    except Exception as e:
        print(f"Error: {e}")

print("Sending simulated L2 data...")
print("=" * 50)

send_tick("000001.SZ", 1, 10.5, 100000)
time.sleep(0.5)

send_tick("000001.SZ", 2, 10.48, 80000)
time.sleep(0.5)

send_tick("600519.SH", 1, 1800.0, 50000)
time.sleep(0.5)

send_tick("600519.SH", 2, 1798.0, 60000)
time.sleep(0.5)

send_tick("000858.SZ", 1, 45.6, 120000)
time.sleep(0.5)

print("=" * 50)
print("Done!")
