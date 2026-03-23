import psutil
import os

current_pid = os.getpid()

print("清理所有ddyj_monitor和PyManager:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            pid = p.info['pid']
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            
            # 跳过当前进程
            if pid == current_pid:
                continue
            
            # 杀掉ddyj_monitor或PyManager
            if 'ddyj_monitor' in cmdline or 'pymanager' in cmdline.lower():
                print(f"终止 PID={pid}: {cmdline[:60]}")
                p.kill()
    except:
        pass

print("\n检查剩余:")
count = 0
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"  PID={p.info['pid']}: {cmdline[:60]}")
                count += 1
    except:
        pass

if count == 0:
    print("  无ddyj_monitor进程")
