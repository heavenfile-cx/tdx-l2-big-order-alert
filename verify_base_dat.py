import os
import sys

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

from tqcenter import tq

init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
if not os.path.exists(init_path):
    init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_launcher.py"
if not os.path.exists(init_path):
    init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor.py"

print(f"使用初始化文件: {init_path}")
result = tq.initialize(init_path)
print(f"TQ初始化结果: {result}, run_id: {tq.run_id}")

if tq.run_id >= 0:
    print("\n尝试获取股票名称:")
    for code in ["000001.SZ", "600000.SH", "300750.SZ", "300364.SZ"]:
        try:
            info = tq.get_stock_info(code)
            print(f"{code}: {info}")
        except Exception as e:
            print(f"{code}: 失败 - {e}")
else:
    print("TQ初始化失败")