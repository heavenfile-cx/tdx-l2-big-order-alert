import psutil

# 检查所有ddyj_monitor进程
print("检查ddyj_monitor进程:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"  PID={p.info['pid']}: {cmdline[:80]}")
    except:
        pass
