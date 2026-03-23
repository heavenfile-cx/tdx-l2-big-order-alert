import psutil
import os

# 找到PyManager进程
print("查找PyManager进程:")
for p in psutil.process_iter(['pid', 'name', 'cmdline', 'cwd']):
    try:
        if p.info['name'] and 'pymanager' in p.info['name'].lower():
            print(f"PID: {p.info['pid']}")
            print(f"Name: {p.info['name']}")
            print(f"CMD: {p.info['cmdline']}")
            print(f"CWD: {p.info['cwd']}")
            print()
    except:
        pass
