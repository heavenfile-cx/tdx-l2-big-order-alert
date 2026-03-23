#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直接测试写入共享内存"""

import sys
sys.path.insert(0, '.')

from tdx_unified_server_with_consumer import SharedMemoryBuffer, StockQuote
from datetime import datetime

print("创建共享内存 (create=True)...")
shm = SharedMemoryBuffer(name="tdx_l2_shared_mem_test", create=True)

print("创建测试数据...")
quote = StockQuote(
    code="600468.SH",
    name="百利电气",
    last_price=9.14,
    open=8.5,
    high=9.52,
    low=8.33,
    close=9.14,
    volume=1000000,
    amount=900000000.0,
    timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    source="TEST"
)

print(f"写入报价: {quote.code}, 价格={quote.last_price}")
result = shm.write_quote(quote)
print(f"写入结果: {result}")

# 读取验证
print("\n读取验证...")
read_quote = shm.read_quote("600468.SH")
print(f"读取结果: {read_quote}")
if read_quote:
    print(f"  code: {read_quote.code}")
    print(f"  name: {read_quote.name}")
    print(f"  price: {read_quote.last_price}")
else:
    print("  读取失败!")

print("\n完成")