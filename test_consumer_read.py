#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试 Consumer 能否读取到数据"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

print("=" * 60)
print("测试 Consumer 数据读取")
print("=" * 60)

redis_client = RedisClient()

# 获取监控股票
stocks = redis_client.get_monitor_stocks()
print(f"\nRedis 中的监控股票：{len(stocks)}只")
for s in stocks[:5]:
    print(f"  - {s}")

# 测试读取数据
print("\n尝试读取股票数据...")
test_stocks = ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH"]

for code in test_stocks:
    snapshot = redis_client.get_stock_snapshot(code)
    if snapshot:
        price = snapshot.get('last_price', 'N/A')
        volume = snapshot.get('volume', 'N/A')
        update_time = snapshot.get('update_time', 0)
        
        # 计算更新时间差
        import time
        age = time.time() - update_time
        
        print(f"\n✅ {code}:")
        print(f"   最新价：{price}")
        print(f"   成交量：{volume}")
        print(f"   数据新鲜度：{age:.1f}秒前")
    else:
        print(f"\n❌ {code}: 无数据")

# 检查服务状态
print("\n" + "=" * 60)
print("TQ 服务状态:")
status = redis_client.client.hgetall("service:tq")
if status:
    for k, v in status.items():
        print(f"  {k}: {v}")
else:
    print("  无服务状态信息")

print("\n" + "=" * 60)
print("✅ 测试完成！")
print("=" * 60)

input("\n按回车退出...")
