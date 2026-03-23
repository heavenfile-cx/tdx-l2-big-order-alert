#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""自动运行 TQ Data Service，失败后自动重试"""

import subprocess
import time
import sys

print("=" * 60)
print("TQ Data Service - 自动重试启动器")
print("=" * 60)
print()

attempt = 1

while True:
    print(f"\n[第{attempt}次尝试] 启动 TQ Data Service...")
    
    result = subprocess.run([sys.executable, "tq_data_service.py"])
    
    print(f"\n程序已退出，退出码：{result.returncode}")
    
    if result.returncode == 0:
        print("程序正常退出，10 秒后重启...")
        time.sleep(10)
    else:
        print("程序异常退出，5 秒后重试...")
        time.sleep(5)
    
    attempt += 1
