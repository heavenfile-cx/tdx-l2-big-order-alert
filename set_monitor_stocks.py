#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""添加监控股票到 Redis"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

redis = RedisClient()

# 清空旧的
redis.client.delete("monitor:stocks")

# 添加 2 个港股
stocks = ["00700.HK", "01211.HK"]  # 腾讯控股、比亚迪股份

print("添加监控股票:")
for s in stocks:
    redis.client.sadd("monitor:stocks", s)
    print(f"  ✅ {s}")

# 验证
result = redis.get_monitor_stocks()
print(f"\nRedis 中有 {len(result)} 只股票:")
for s in result:
    print(f"  - {s}")

print("\n✅ 完成！现在可以启动 TQ Data Service 了")
