# -*- coding: utf-8 -*-
"""
简单 Socket 服务器测试
"""
import socket
import threading
import time

PORT = 5001  # 用不同的端口

def handle_client(client_socket, address):
    print(f"[新连接] {address}")
    data = client_socket.recv(4096)
    print(f"[收到数据] {len(data)} 字节")
    print(f"[数据内容] {data}")
    client_socket.close()

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", PORT))
    server.listen(5)
    print(f"服务器启动，监听端口: {PORT}")
    
    while True:
        client, addr = server.accept()
        threading.Thread(target=handle_client, args=(client, addr)).start()

if __name__ == "__main__":
    start_server()
