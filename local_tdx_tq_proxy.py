#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通达信TQ信号本地代理
接收服务器推送的消息，转发到通达信TQ策略信号列表

运行在通达信TQ策略环境下
"""

import socket
import threading
import json
import sys
import os
import io
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

running = True

def log(msg):
    """输出日志到TQ控制台"""
    print(f"[TQ代理] {msg}", flush=True)

TDX_PATHS = [
    r'D:\new_tdx64\PYPlugins',
    r'D:\new_tdx64\PYPlugins\user',
    r'D:\new_tdx64\PYPlugins\sys',
    r'D:\new_tdx64\quant\python',
]

for p in TDX_PATHS:
    if p not in sys.path:
        sys.path.insert(0, p)

log("正在初始化...")

tq = None

try:
    from tqcenter import tq
    tq._initialized = False
    tq.run_id = -1
    tq.initialize(__file__)
    log("TQ框架初始化成功")
except Exception as e:
    log(f"TQ初始化失败: {e}")
    time.sleep(5)
    raise

PROXY_HOST = "0.0.0.0"
PROXY_PORT = 19999

def handle_client(conn, addr):
    """处理单个服务器连接的消息"""
    log(f"服务器 {addr} 已连接")
    try:
        while running:
            data = conn.recv(4096).decode('utf-8')
            if not data:
                break

            lines = data.split('\n')
            for line in lines:
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)

                    tq_msg = {
                        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "strategy": msg.get("strategy_name", "大单预警"),
                        "type": msg.get("msg_type", "SIGNAL"),
                        "content": msg.get("content", "")
                    }

                    tq.send_signal(tq_msg)
                    log(f"已推送: {tq_msg['content'][:50]}...")
                    conn.send(b"OK\n")
                except json.JSONDecodeError:
                    conn.send(b"ERROR: Invalid JSON\n")
                except Exception as e:
                    log(f"处理消息失败: {e}")
                    conn.send(f"ERROR: {e}\n".encode('utf-8'))
    except Exception as e:
        log(f"连接异常: {e}")
    finally:
        conn.close()
        log(f"服务器 {addr} 已断开")

def start_proxy():
    """启动本地TCP代理"""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((PROXY_HOST, PROXY_PORT))
        server.listen(5)
        log(f"代理已启动，监听 {PROXY_HOST}:{PROXY_PORT}")
        log("等待服务器连接...")

        while running:
            server.settimeout(1)
            try:
                conn, addr = server.accept()
                thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
                thread.start()
            except socket.timeout:
                continue
    except Exception as e:
        log(f"服务器错误: {e}")
    finally:
        server.close()
        log("代理已停止")

if __name__ == "__main__":
    start_proxy()
