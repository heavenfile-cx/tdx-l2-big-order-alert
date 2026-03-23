# Test script to simulate ddyj_monitor_l2_full.py scenario
import sys
import os

# 添加路径
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

print("=" * 60)
print("Simulating ddyj_monitor_l2_full.py TQ initialization")
print("=" * 60)

# 模拟第 31 行：tq = None
print("\n1. Setting tq = None (line 31)")
tq = None
print(f"   tq = {tq}")

# 模拟第 152 行：parse_sector_expression 中的导入
print("\n2. Simulating parse_sector_expression import (line 204):")
try:
    from tqcenter import tq as tq_module
    print(f"   from tqcenter import tq as tq_module")
    print(f"   tq_module = {tq_module}")
    print(f"   hasattr _initialized: {hasattr(tq_module, '_initialized')}")
    if hasattr(tq_module, '_initialized'):
        print(f"   _initialized: {tq_module._initialized}")
    
    # 检查条件
    if hasattr(tq_module, '_initialized') and tq_module._initialized:
        print(f"   Condition TRUE: would set global tq = tq_module")
        tq = tq_module
    else:
        print(f"   Condition FALSE: global tq remains {tq}")
except Exception as e:
    print(f"   ERROR: {e}")
    import traceback
    traceback.print_exc()

# 模拟第 352 行：get_sector_stocks 中的导入
print("\n3. Simulating get_sector_stocks import (line 366):")
try:
    from tqcenter import tq as tq_module
    print(f"   from tqcenter import tq as tq_module")
    print(f"   tq_module = {tq_module}")
    
    if hasattr(tq_module, '_initialized') and tq_module._initialized:
        print(f"   Condition TRUE: would set global tq = tq_module")
        tq = tq_module
    else:
        print(f"   Condition FALSE: global tq remains {tq}")
except Exception as e:
    print(f"   ERROR: {e}")

# 模拟第 611-628 行：主程序初始化（修改前的版本）
print("\n4. Simulating main init (OLD version - line 614-617):")
tq = None
try:
    from tqcenter import tq as tq_module
    print(f"   from tqcenter import tq as tq_module")
    print(f"   tq_module = {tq_module}")
    print(f"   Calling tq_module.initialize(__file__)...")
    result = tq_module.initialize(__file__)
    print(f"   Initialize result: {result}")
    print(f"   Setting tq = tq_module")
    tq = tq_module
    print(f"   ✓ tq initialized")
    print(f"   tq = {tq}")
    
    # 测试调用
    print(f"   Testing tq.get_market_snapshot('000001.SZ')...")
    snapshot = tq.get_market_snapshot("000001.SZ")
    if snapshot:
        print(f"   ✓ SUCCESS! Got snapshot")
    else:
        print(f"   ✗ FAILED! Snapshot is None")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    tq = None

# 模拟第 611-628 行：主程序初始化（修改后的版本）
print("\n5. Simulating main init (NEW version - line 615-618):")
tq = None
try:
    from tqcenter import tq
    print(f"   from tqcenter import tq")
    print(f"   tq = {tq}")
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
    print(f"   Calling tq.initialize({tdx_plugin_path})...")
    result = tq.initialize(tdx_plugin_path)
    print(f"   Initialize result: {result}")
    print(f"   tq = {tq}")
    
    # 测试调用
    print(f"   Testing tq.get_market_snapshot('000001.SZ')...")
    snapshot = tq.get_market_snapshot("000001.SZ")
    if snapshot:
        print(f"   ✓ SUCCESS! Got snapshot")
    else:
        print(f"   ✗ FAILED! Snapshot is None")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    tq = None

# 关键测试：检查两种导入方式的区别
print("\n6. Testing import difference:")
print("   Version A: from tqcenter import tq as tq_module")
print("   Version B: from tqcenter import tq")

# 清除模块缓存（如果可能）
# 注意：实际上模块已经加载到内存，不能真正清除

# 测试 A
tq_A = None
from tqcenter import tq as tq_module_A
tq_A = tq_module_A
print(f"   A: tq_A = {tq_A}")

# 测试 B
tq_B = None
from tqcenter import tq as tq_B_direct
tq_B = tq_B_direct
print(f"   B: tq_B = {tq_B}")

print(f"   tq_A is tq_B: {tq_A is tq_B}")
print(f"   Both reference same module: {tq_A is tq_B}")

print("\n" + "=" * 60)
print("Test completed")
print("=" * 60)
