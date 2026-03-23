#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试600468是否可通过ConsumerAPI获取"""

import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import init_consumer_only, get_consumer_api

print("=" * 60)
print("1. 初始化ConsumerAPI共享内存...")
print("=" * 60)
init_consumer_only("tdx_l2_shared_mem")

print("=" * 60)
print("2. 获取ConsumerAPI实例...")
print("=" * 60)
api = get_consumer_api()

# 测试获取600468.SH的报价
print("=" * 60)
print("测试通过ConsumerAPI获取600468.SH数据")
print("=" * 60)

try:
    quote = api.get_stock_quote("600468.SH")
    if quote:
        print(f"代码: {quote.code}")
        print(f"名称: {quote.name}")
        print(f"最新价: {quote.last_price}")
        print(f"成交量: {quote.volume}")
        print(f"成交额: {quote.amount}")
        print(f"时间: {quote.timestamp}")
        print(f"数据源: {quote.source}")
    else:
        print("获取报价失败: quote is None")
except Exception as e:
    print(f"获取报价异常: {e}")

print()

# 尝试批量获取
try:
    quotes = api.get_batch_quotes(["600468.SH", "000001.SZ"])
    print(f"批量获取返回 {len(quotes)} 条数据")
    for q in quotes:
        print(f"  {q.code}: {q.last_price}, 成交额={q.amount}")
except Exception as e:
    print(f"批量获取异常: {e}")

print()
print("=" * 60)
print("测试完成")
print("=" * 60)