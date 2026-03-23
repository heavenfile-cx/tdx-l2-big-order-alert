#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""TQ Data Service 启动器 - 清理旧进程并启动"""

import subprocess
import sys
import time

print("=" * 60)
print("TQ Data Service 启动器")
print("=" * 60)
print()

# 清理旧进程
print("清理旧进程...")
subprocess.run([sys.executable, "cleanup_processes.py"])
print()

# 启动 TQ 服务
print("启动 TQ Data Service...")
result = subprocess.run([sys.executable, "tq_data_service.py"])

print()
print(f"程序已退出，退出码：{result.returncode}")

if result.returncode == 0:
    print("✅ 程序正常运行结束")
else:
    print(f"⚠️ 程序异常退出 ({result.returncode})")

input("\n按回车退出...")
