#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# DDYJ Monitor L2 启动器
# 解决通达信自动启动重复进程的问题

import os
import sys

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

# 单实例检测 - 使用不同的锁文件
LOCK_FILE = os.path.join(os.path.dirname(__file__), "ddyj_monitor_l2.lock")

def check_single_instance():
    try:
        if os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, 'r') as f:
                pid = f.read().strip()
            if pid:
                try:
                    import psutil
                    if psutil.pid_exists(int(pid)):
                        return False
                except:
                    pass
        
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
        return True
    except Exception as e:
        print(f"单实例检测失败: {e}")
        return True

if not check_single_instance():
    print("已有DDYJ Monitor实例在运行，退出...")
    sys.exit(0)

if __name__ == "__main__":
    import ddyj_monitor_l2_full
