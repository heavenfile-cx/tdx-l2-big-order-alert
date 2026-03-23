import psutil
import os

# 尝试关闭所有ddyj_monitor旧进程
target_pids = [9304, 14028, 21224, 10856]
current_pid = os.getpid()

for pid in target_pids:
    if pid == current_pid:
        print(f"PID {pid}: 跳过当前进程")
        continue
    try:
        p = psutil.Process(pid)
        cmdline = ' '.join(p.cmdline()) if p.cmdline() else ''
        if 'ddyj_monitor' in cmdline:
            print(f"正在终止 PID={pid}: {cmdline[:50]}")
            p.kill()
            print(f"已终止 PID={pid}")
    except psutil.NoSuchProcess:
        print(f"PID {pid}: 不存在")
    except Exception as e:
        print(f"PID {pid}: 错误 - {e}")

print("\n检查剩余Python进程:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"  PID={p.info['pid']}: {cmdline[:60]}")
    except:
        pass
