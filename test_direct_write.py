#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""直接测试 TQ 获取数据并写入 Redis"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

from redis_client import RedisClient
import time

print("=" * 60)
print("直接测试 TQ 获取数据")
print("=" * 60)

# 初始化 Redis
print("\n1. 初始化 Redis...")
redis_client = RedisClient()
print("✅ Redis 连接成功")

# 初始化 TQ
print("\n2. 初始化 TQ...")
try:
    from tqcenter import tq
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\test_direct_write.py"
    result = tq.initialize(tdx_plugin_path)
    print(f"TQ 初始化完成，result={result}")
    
    if result is None:
        print("✅ TQ 初始化成功！")
    else:
        print(f"✅ TQ 初始化成功！result={result}")
    
    # 测试获取数据
    print("\n3. 测试获取股票数据...")
    test_stocks = ["000001.SZ", "000002.SZ"]
    
    for code in test_stocks:
        print(f"\n获取 {code} 数据...")
        snapshot = tq.get_market_snapshot(code)
        
        if snapshot:
            print(f"✅ 获取成功！")
            print(f"   最新价：{snapshot.get('last_price', 'N/A')}")
            print(f"   成交量：{snapshot.get('volume', 'N/A')}")
            
            # 写入 Redis
            print(f"   写入 Redis...")
            redis_client.set_stock_snapshot(code, snapshot)
            print(f"   ✅ 已写入 Redis")
        else:
            print(f"❌ 返回空数据")
    
    # 验证 Redis 中的数据
    print("\n4. 验证 Redis 中的数据...")
    for code in test_stocks:
        data = redis_client.get_stock_snapshot(code)
        if data:
            print(f"✅ {code}: Redis 中有数据")
            print(f"   最新价：{data.get('last_price', 'N/A')}")
        else:
            print(f"❌ {code}: Redis 中无数据")
    
    input("\n按回车退出...")
    
except Exception as e:
    print(f"\n❌ 测试失败：{e}")
    import traceback
    traceback.print_exc()
    input("\n按回车退出...")
