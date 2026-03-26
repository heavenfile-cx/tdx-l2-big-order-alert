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

test_paths = [
    r"D:\new_tdx64\PYPlugins\user\start_tdx_server.py",
    r"D:\new_tdx64\PYPlugins\user\l2_data_server.py",
    r"D:\new_tdx64\PYPlugins\user\tq_init.py",
    "",
]

for init_file in test_paths:
    print(f"\n尝试初始化路径: {init_file or '(空字符串)'}")
    try:
        result = tq.initialize(init_file)
        print(f"结果: {result}, run_id: {tq.run_id}")
        if tq.run_id >= 0:
            print("成功！")
            break
    except Exception as e:
        print(f"失败: {e}")
