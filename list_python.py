import psutil
import os

# 检查所有Python进程
print("所有Python进程:")
for p in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            print(f"PID={p.info['pid']} CMD={cmdline[:70]}")
    except:
        pass
