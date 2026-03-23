#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""查看 Redis 中的监控股票"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

print("=" * 60)
print("查看 Redis 中的监控股票")
print("=" * 60)

redis_client = RedisClient()

# 获取监控股票
stocks = redis_client.get_monitor_stocks()

print(f"\n监控股票数量：{len(stocks)}")
print("股票列表:")
for s in stocks:
    print(f"  - {s}")

input("\n按回车退出...")
