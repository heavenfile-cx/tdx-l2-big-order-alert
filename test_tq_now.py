# 快速测试 TQ 是否可用
import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")

print("测试 TQ 初始化...")

try:
    from tqcenter import tq
    result = tq.initialize(r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py")
    
    if result:
        print(f"✅ TQ 初始化成功！result = {result}")
        
        # 测试获取数据
        print("\n测试获取股票数据...")
        snapshot = tq.get_market_snapshot("000001.SZ")
        if snapshot:
            print(f"✅ 获取到数据：{snapshot.get('last_price', 'N/A')}")
        else:
            print("⚠️ 无数据（非交易时间正常）")
    else:
        print(f"❌ TQ 初始化失败！result = {result}")
        print("可能被其他程序占用")
        
except Exception as e:
    print(f"❌ 错误：{e}")
    import traceback
    traceback.print_exc()

input("\n按回车退出...")
