#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""快速测试 TQ 初始化"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

print("=" * 60)
print("快速测试 TQ 初始化")
print("=" * 60)

try:
    from tqcenter import tq
    print("\n正在初始化 TQ...")
    
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\test_tq_quick.py"
    result = tq.initialize(tdx_plugin_path)
    
    print(f"初始化完成，result={result}")
    
    if result is None:
        print("✅ TQ 初始化成功！(result=None 是正常的)")
    else:
        print(f"✅ TQ 初始化成功！result={result}")
    
    # 测试获取股票数据
    print("\n测试获取 000001.SZ 数据...")
    try:
        snapshot = tq.get_market_snapshot("000001.SZ")
        if snapshot:
            print(f"✅ 获取成功！")
            print(f"   最新价：{snapshot.get('last_price', 'N/A')}")
            print(f"   成交量：{snapshot.get('volume', 'N/A')}")
        else:
            print("❌ 返回空数据")
    except Exception as e:
        print(f"❌ 获取失败：{e}")
    
    input("\n按回车退出...")
    
except Exception as e:
    print(f"\n❌ TQ 初始化失败：{e}")
    import traceback
    traceback.print_exc()
    input("\n按回车退出...")
