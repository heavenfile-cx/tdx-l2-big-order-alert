#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""最简化 TQ 测试"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

print("=" * 60)
print("最简化 TQ 初始化测试")
print("=" * 60)

try:
    from tqcenter import tq
    
    print("\n尝试初始化 TQ...")
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\test_simple.py"
    result = tq.initialize(tdx_plugin_path)
    
    print(f"初始化结果：{result}")
    
    if result:
        print("✅ TQ 初始化成功！")
        
        # 测试获取数据
        print("\n测试获取 000001.SZ 数据...")
        snapshot = tq.get_market_snapshot("000001.SZ")
        
        if snapshot:
            print(f"✅ 获取成功！")
            print(f"   最新价：{snapshot.get('last_price', 'N/A')}")
        else:
            print("❌ 返回空数据")
    else:
        print("❌ TQ 初始化返回 False")
        print("   可能原因：TQ 已被其他程序占用")
        
except Exception as e:
    print(f"❌ 初始化失败：{e}")
    import traceback
    traceback.print_exc()

input("\n按回车退出...")
