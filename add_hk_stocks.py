#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""添加港股到监控股票列表"""

import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

print("=" * 60)
print("添加港股到监控股票列表")
print("=" * 60)

redis_client = RedisClient()

# 添加 2 个港股（腾讯控股、阿里巴巴）
hk_stocks = [
    "00700.HK",  # 腾讯控股
    "09988.HK",  # 阿里巴巴
]

print(f"\n添加 {len(hk_stocks)} 个港股:")
for stock in hk_stocks:
    redis_client.client.sadd("monitor:stocks", stock)
    print(f"  ✅ {stock}")

# 验证
stocks = redis_client.get_monitor_stocks()
print(f"\n监控股票列表：{len(stocks)}只")
for s in stocks:
    print(f"  - {s}")

print("\n✅ 添加完成！")

input("\n按回车退出...")
