import psutil
import os

current_pid = os.getpid()

print("强制清理所有ddyj_monitor进程:")
killed = []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            pid = p.info['pid']
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"终止 PID={pid}: {cmdline[:50]}")
                p.kill()
                killed.append(pid)
    except:
        pass

print(f"\n共终止 {len(killed)} 个进程")
