# Test to find the bug in get_sector_stocks function
import sys
import os

# 添加路径
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tqcenter import tq

# 初始化 TQ
tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
tq.initialize(tdx_plugin_path)
print(f"TQ initialized: {hasattr(tq, '_initialized') and tq._initialized}")

print("=" * 60)
print("Testing get_sector_stocks logic bug")
print("=" * 60)

# 模拟 ddyj_monitor_l2_full.py 中的 get_sector_stocks 函数逻辑
def test_get_sector_stocks_bug():
    """
    问题出在第 352-372 行的逻辑：
    
    def get_sector_stocks(sector_expr, tq_available=False):
        global tq  # <-- 声明使用全局变量 tq
        
        stocks = []
        ...
        
        try:
            from tqcenter import tq as tq_module  # <-- 这里又导入了 tq
            if hasattr(tq_module, '_initialized') and tq_module._initialized:
                tq = tq_module  # <-- 赋值给全局变量 tq
        except:
            pass
        
        tq_available = tq is not None  # <-- 检查 tq 是否为 None
        ...
    """
    
    # 第 31 行定义的全局变量
    tq_global = None
    print(f"\n1. Initial tq_global (line 31): {tq_global}")
    
    # 第 615 行：主程序初始化
    print(f"\n2. Main program initialization (line 615):")
    from tqcenter import tq as tq_main
    tq_main.initialize(tdx_plugin_path)
    tq_global = tq_main
    print(f"   After init, tq_global = {tq_global}")
    print(f"   tq_global is not None: {tq_global is not None}")
    
    # 第 366 行：get_sector_stocks 中的导入
    print(f"\n3. get_sector_stocks import (line 366):")
    from tqcenter import tq as tq_module
    print(f"   tq_module = {tq_module}")
    print(f"   tq_module._initialized = {getattr(tq_module, '_initialized', 'N/A')}")
    
    # 检查条件
    if hasattr(tq_module, '_initialized') and tq_module._initialized:
        print(f"   Condition TRUE: setting tq_global = tq_module")
        tq_global = tq_module
    else:
        print(f"   Condition FALSE: tq_global remains {tq_global}")
    
    # 第 372 行：检查 tq_available
    tq_available = tq_global is not None
    print(f"\n4. tq_available = tq_global is not None: {tq_available}")
    
    # 关键问题测试：如果 tq 在第 31 行被设置为 None
    # 但在第 615 行被正确初始化
    # 那么在第 366 行的导入会不会有问题？
    
    print(f"\n5. Testing potential issue:")
    print(f"   tq_module from import: {tq_module}")
    print(f"   tq_global after assignment: {tq_global}")
    print(f"   tq_module is tq_global: {tq_module is tq_global}")
    
    # 实际调用测试
    print(f"\n6. Testing actual TQ calls:")
    try:
        result = tq_module.get_stock_list_in_sector("储能", block_type=11)
        print(f"   tq_module.get_stock_list_in_sector('储能', 11): {len(result) if result else 0} stocks")
    except Exception as e:
        print(f"   ERROR with tq_module: {e}")
    
    try:
        result = tq_global.get_stock_list_in_sector("储能", block_type=11)
        print(f"   tq_global.get_stock_list_in_sector('储能', 11): {len(result) if result else 0} stocks")
    except Exception as e:
        print(f"   ERROR with tq_global: {e}")

# 运行测试
test_get_sector_stocks_bug()

# 额外测试：检查 parse_sector_expression 中的问题
print("\n" + "=" * 60)
print("Testing parse_sector_expression logic")
print("=" * 60)

def test_parse_sector_expression():
    """
    parse_sector_expression 第 204-209 行：
    try:
        from tqcenter import tq as tq_module
        if hasattr(tq_module, '_initialized') and tq_module._initialized:
            global tq
            tq = tq_module
    except:
        pass
    
    问题：这里的 global tq 声明在函数内部
    但 tq 在主程序中已经被赋值为 tq_module
    这会导致什么问题？
    """
    
    print(f"\n1. Before function call, tq_global = {tq}")
    
    # 模拟函数内的逻辑
    def mock_parse_sector_expression():
        global tq
        try:
            from tqcenter import tq as tq_module
            print(f"   Inside function: tq_module = {tq_module}")
            print(f"   tq_module._initialized = {getattr(tq_module, '_initialized', 'N/A')}")
            
            if hasattr(tq_module, '_initialized') and tq_module._initialized:
                print(f"   Setting global tq = tq_module")
                tq = tq_module
            else:
                print(f"   Not setting global tq (condition false)")
        except Exception as e:
            print(f"   Exception: {e}")
    
    mock_parse_sector_expression()
    print(f"2. After function call, tq_global = {tq}")

test_parse_sector_expression()

print("\n" + "=" * 60)
print("CONCLUSION:")
print("=" * 60)
print("""
潜在问题分析：

1. 第 31 行：tq = None
   - 这定义了一个全局变量 tq

2. 第 615-617 行：主程序初始化
   from tqcenter import tq as tq_module
   tq_module.initialize(__file__)
   tq = tq_module
   - 这里 tq 被正确赋值为 tq_module

3. 第 366-368 行：get_sector_stocks 函数内
   from tqcenter import tq as tq_module
   if hasattr(tq_module, '_initialized') and tq_module._initialized:
       tq = tq_module
   - 这里又导入了一次 tq_module
   - 但 tq_module 和主程序的 tq 是同一个模块对象
   - 所以这个赋值是多余的

4. 第 204-207 行：parse_sector_expression 函数内
   from tqcenter import tq as tq_module
   if hasattr(tq_module, '_initialized') and tq_module._initialized:
       global tq
       tq = tq_module
   - 同样的问题，重复赋值

真正的 BUG 可能在哪里？

✓ 如果 TQ 初始化失败（抛出异常），那么 tq 保持为 None
✓ 后续的 tq.get_market_snapshot() 调用会失败
✓ 错误日志不够详细，没有打印 traceback

建议修复：
1. 添加详细的错误日志（包括 traceback）
2. 移除函数内重复的 tq 导入和赋值
3. 确保初始化路径正确
""")
