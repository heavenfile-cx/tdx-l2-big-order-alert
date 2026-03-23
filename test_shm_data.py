#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试共享内存实际数据"""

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

if not api:
    print("ERROR: 无法获取ConsumerAPI实例")
    sys.exit(1)

print(f"ConsumerAPI.block_loader: {api.block_loader}")
print(f"ConsumerAPI.shm: {api.shm}")

print()
print("=" * 60)
print("3. 测试获取600468.SH...")
print("=" * 60)

quote = api.get_stock_quote("600468.SH")
print(f"get_stock_quote('600468.SH') = {quote}")

print()
print("=" * 60)
print("4. 测试获取000001.SZ (蓝筹股)...")
print("=" * 60)

quote2 = api.get_stock_quote("000001.SZ")
print(f"get_stock_quote('000001.SZ') = {quote2}")

print()
print("=" * 60)
print("5. get_batch_quotes 返回结构分析...")
print("=" * 60)

try:
    result = api.get_batch_quotes(["600468.SH", "000001.SZ"])
    print(f"返回类型: {type(result)}")
    print(f"返回内容: {result}")

    if isinstance(result, dict):
        for code, data in result.items():
            print(f"  {code}: type={type(data)}, value={data}")
    elif isinstance(result, (list, tuple)):
        for i, item in enumerate(result):
            print(f"  [{i}]: type={type(item)}, value={item}")
except Exception as e:
    print(f"异常: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 60)
print("6. 检查共享内存中的股票数量...")
print("=" * 60)

try:
    shm = api.shm
    print(f"共享内存name: {shm.name}")
    print(f"共享内存size: {shm.size}")

    # 尝试读取header
    shm.shm.seek(0)
    header_data = shm.shm.read(4096)
    print(f"Header前100字节: {header_data[:100]}")

except Exception as e:
    print(f"检查共享内存异常: {e}")

print()
print("=" * 60)
print("测试完成")
print("=" * 60)