#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""验证 Redis 中的数据"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

print("=" * 60)
print("验证 Redis 数据")
print("=" * 60)

try:
    redis_client = RedisClient()
    print("✅ Redis 连接成功\n")
    
    # 获取监控股票列表
    stocks = redis_client.get_monitor_stocks()
    print(f"监控股票列表：{len(stocks)}只")
    for s in stocks[:5]:
        print(f"  - {s}")
    if len(stocks) > 5:
        print(f"  ... 还有{len(stocks)-5}只")
    print()
    
    # 获取股票快照
    if stocks:
        print(f"获取股票快照数据...")
        for code in stocks[:3]:  # 测试前 3 只
            snapshot = redis_client.get_stock_snapshot(code)
            if snapshot:
                print(f"\n✅ {code}:")
                print(f"   最新价：{snapshot.get('last_price', 'N/A')}")
                print(f"   成交量：{snapshot.get('volume', 'N/A')}")
                print(f"   更新时间：{snapshot.get('update_time', 'N/A')}")
            else:
                print(f"\n❌ {code}: 无数据")
    
    # 获取服务状态
    print("\n" + "=" * 60)
    print("TQ 服务状态:")
    status = redis_client.client.hgetall("service:tq")
    if status:
        for k, v in status.items():
            print(f"  {k}: {v}")
    else:
        print("  无服务状态信息")
    
except Exception as e:
    print(f"❌ 验证失败：{e}")
    import traceback
    traceback.print_exc()

input("\n按回车退出...")
