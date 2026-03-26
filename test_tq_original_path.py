import time
import sys
import os

sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

print("=" * 50)
print("测试tqcenter基础初始化 - 使用原始程序路径")
print("=" * 50)

from tqcenter import tq

print(f"1. tq模块: {tq}")
print(f"   tq._initialized: {getattr(tq, '_initialized', 'N/A')}")
print(f"   tq.run_id: {getattr(tq, 'run_id', 'N/A')}")

tq._initialized = False
tq.run_id = -1

print("\n2. 重置状态后:")
print(f"   tq._initialized: {tq._initialized}")
print(f"   tq.run_id: {tq.run_id}")

init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
print(f"\n3. 尝试初始化，路径: {init_path}")
print(f"   文件存在: {os.path.exists(init_path)}")

try:
    result = tq.initialize(init_path)
    print(f"   初始化结果: {result}")
    print(f"   tq.run_id: {tq.run_id}")
    
    if tq.run_id >= 0:
        print("\n4. 初始化成功！测试数据拉取...")
        try:
            snapshot = tq.get_market_snapshot("000001.SZ")
            if snapshot:
                print(f"   快照数据: {snapshot}")
            else:
                print("   快照数据为空")
        except Exception as e:
            print(f"   数据拉取失败: {e}")
        
        print("\n5. 关闭连接...")
        tq.close()
        print("   连接已关闭")
    else:
        print(f"\n初始化失败，run_id: {tq.run_id}")
        
except Exception as e:
    print(f"\n初始化失败: {e}")
    import traceback
    traceback.print_exc()
