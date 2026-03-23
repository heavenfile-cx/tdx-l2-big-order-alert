# 测试 TQ 初始化
import sys
import time

sys.path.insert(0, r"D:\new_tdx64\PYPlugins")

print("Testing TQ initialization...")

try:
    from tqcenter import tq
    
    print("TQ module loaded successfully")
    
    # 尝试初始化
    plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
    print(f"Initializing TQ with plugin path: {plugin_path}")
    
    result = tq.initialize(plugin_path)
    print(f"TQ initialize result: {result}")
    
    if result:
        print("SUCCESS: TQ initialized!")
        
        # 测试获取数据
        test_stock = "000001.SZ"
        print(f"Testing get_market_snapshot({test_stock})...")
        snapshot = tq.get_market_snapshot(test_stock)
        
        if snapshot:
            print(f"Snapshot received: {snapshot}")
        else:
            print("No snapshot received (normal in non-trading hours)")
    else:
        print("FAILED: TQ initialize returned False")
        print("This means another program is already using TQ")
        
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()

print("\nTest completed")
