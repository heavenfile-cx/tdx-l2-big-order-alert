import sys
import os
from datetime import datetime, time as dt_time

sys.path.insert(0, r'D:\new_tdx64\PYPlugins')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

TRADING_START = dt_time(9, 15)
TRADING_END = dt_time(15, 5)

def is_trading_time():
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    current_time = now.time()
    return TRADING_START <= current_time <= TRADING_END

print("=" * 50)
print("服务器状态检查")
print("=" * 50)

now = datetime.now()
print(f"当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"当前时段: {'交易时段' if is_trading_time() else '非交易时段'}")
print(f"交易时段: {TRADING_START} - {TRADING_END}")

import psutil
print("\nPython进程检查:")
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['name'] and 'python' in proc.info['name'].lower():
            cmdline = ' '.join(proc.info.get('cmdline', []))
            if any(k in cmdline for k in ['tdx', 'ddyj', 'server', 'monitor']):
                print(f"  PID={proc.pid}: {cmdline[:80]}...")
    except:
        pass

print("\n共享内存检查:")
try:
    import mmap
    shm = mmap.mmap(0, 100 * 1024 * 1024, "tdx_l2_shared_mem")
    shm.seek(0)
    header = shm.read(4096)
    print(f"  ✅ 共享内存可访问")
    shm.close()
except Exception as e:
    print(f"  ⚠️ 共享内存访问失败: {e}")

print("\n" + "=" * 50)