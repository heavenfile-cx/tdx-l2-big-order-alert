import psutil
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            if 'ddyj_monitor' in cmdline:
                print(f"Killing PID={p.info['pid']}")
                p.kill()
    except:
        pass
