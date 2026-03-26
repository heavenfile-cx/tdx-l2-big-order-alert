# -*- coding: utf-8 -*-
import os
import sys

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

from tqcenter import tq

print("=" * 50)
print("TQ初始化测试")
print("=" * 50)

tq._initialized = False
tq.run_id = -1

init_path = os.path.join(os.getcwd(), "test_init.py")
print(f"初始化路径: {init_path}")

try:
    result = tq.initialize(init_path)
    print(f"初始化结果: {result}")
    print(f"run_id: {tq.run_id}")
    
    if tq.run_id >= 0:
        print("初始化成功！")
        print("测试获取快照...")
        snapshot = tq.get_market_snapshot("000001.SZ")
        print(f"快照: {snapshot}")
        tq.close()
    else:
        print("初始化失败")
except Exception as e:
    print(f"异常: {e}")
    import traceback
    traceback.print_exc()
