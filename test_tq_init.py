# TQ Initialization Test Script
import sys
import os

# 添加 TDX 插件路径
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

print("=" * 60)
print("TQ Initialization Test")
print("=" * 60)

# 测试 1: 检查 __file__ 的值
print(f"\n1. __file__ = {__file__}")

# 测试 2: 导入 tqcenter 模块
print("\n2. Importing tqcenter...")
try:
    from tqcenter import tq
    print(f"   ✓ tq module imported successfully")
    print(f"   tq = {tq}")
    print(f"   type(tq) = {type(tq)}")
except Exception as e:
    print(f"   ✗ Failed to import tq: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 3: 检查 tq 模块的属性
print("\n3. Checking tq module attributes:")
print(f"   hasattr 'initialize': {hasattr(tq, 'initialize')}")
print(f"   hasattr '_initialized': {hasattr(tq, '_initialized')}")
if hasattr(tq, '_initialized'):
    print(f"   _initialized value: {tq._initialized}")

# 测试 4: 尝试不同的初始化路径
print("\n4. Testing different initialization paths:")

test_paths = [
    __file__,
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py",
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2.py",
]

for i, path in enumerate(test_paths, 1):
    print(f"\n   Test 4.{i}: Initialize with path = {path}")
    print(f"   Path exists: {os.path.exists(path)}")
    
    try:
        # 重新导入 tq 模块（如果可能）
        if 'tqcenter' in sys.modules:
            # 注意：模块不能真正重新加载，但可以测试
            pass
        
        result = tq.initialize(path)
        print(f"   ✓ Initialize result: {result}")
        print(f"   After init - hasattr '_initialized': {hasattr(tq, '_initialized')}")
        if hasattr(tq, '_initialized'):
            print(f"   After init - _initialized: {tq._initialized}")
        
        # 测试是否能调用 get_market_snapshot
        try:
            snapshot = tq.get_market_snapshot("000001.SZ")
            if snapshot:
                print(f"   ✓ get_market_snapshot works! Sample: {str(snapshot)[:100]}...")
            else:
                print(f"   ⚠ get_market_snapshot returned None")
        except Exception as e:
            print(f"   ✗ get_market_snapshot failed: {e}")
            
    except Exception as e:
        print(f"   ✗ Initialize failed: {e}")
        import traceback
        traceback.print_exc()

# 测试 5: 检查全局 tq 变量赋值问题
print("\n5. Testing global tq variable assignment:")
print(f"   Before assignment: tq = {tq}")

# 模拟 ddyj_monitor_l2_full.py 中的赋值
tq_copy = tq
print(f"   After tq_copy = tq: tq_copy = {tq_copy}")
print(f"   tq_copy is tq: {tq_copy is tq}")

# 测试 6: 检查模块重新导入行为
print("\n6. Testing module re-import behavior:")
try:
    from tqcenter import tq as tq_module
    print(f"   from tqcenter import tq as tq_module")
    print(f"   tq_module = {tq_module}")
    print(f"   tq_module is tq: {tq_module is tq}")
except Exception as e:
    print(f"   ✗ Re-import failed: {e}")

print("\n" + "=" * 60)
print("Test completed")
print("=" * 60)
