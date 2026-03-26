import sys
import os

tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

print(f"sys.path: {sys.path[:3]}")

from tqcenter import tq
print(f"tq module: {tq}")
print(f"tq._initialized: {getattr(tq, '_initialized', 'N/A')}")
print(f"tq.run_id: {getattr(tq, 'run_id', 'N/A')}")

tq._initialized = False
tq.run_id = -1

init_file = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
print(f"Initializing with: {init_file}")
print(f"File exists: {os.path.exists(init_file)}")

result = tq.initialize(init_file)
print(f"Initialize result: {result}")

if result is not None and result < 0:
    print("TQ initialization failed!")
else:
    print("TQ initialization success!")
    print(f"tq._initialized: {getattr(tq, '_initialized', 'N/A')}")
    print(f"tq.run_id: {getattr(tq, 'run_id', 'N/A')}")
