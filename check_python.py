import psutil
import os

current_pid = os.getpid()
current_script = os.path.basename(__file__)

print(f"Current PID: {current_pid}")
print(f"Current script: {current_script}")
print("\nPython processes:")
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.info['name'] and p.info['name'].lower() == 'python.exe':
            cmdline = ' '.join(p.info['cmdline']) if p.info['cmdline'] else ''
            pid = p.info['pid']
            marker = " <-- CURRENT" if pid == current_pid else ""
            marker += " <-- CURRENT SCRIPT" if current_script in cmdline else ""
            print(f"  PID={pid}{marker}")
            print(f"    CMD: {cmdline[:100]}")
    except:
        pass
