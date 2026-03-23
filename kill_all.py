import psutil
import os

current_pid = os.getpid()

print("清理所有ddyj_monitor进程:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            pid = p.info['pid']
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline and pid != current_pid:
                print(f"正在终止 PID={pid}: {cmdline[:60]}")
                p.kill()
                print(f"已终止 PID={pid}")
    except:
        pass

print("\n检查剩余:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"  PID={p.info['pid']}: {cmdline[:60]}")
    except:
        pass
