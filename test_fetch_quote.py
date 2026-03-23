#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直接测试TQ fetch_quote"""

import sys
sys.path.insert(0, '.')

from tdx_unified_server_with_consumer import TQDataFetcher

fetcher = TQDataFetcher()
print(f"TQ连接状态: {fetcher.connected}")

if fetcher.connected:
    print("\n测试 fetch_quote('600468.SH'):")
    quote = fetcher.fetch_quote('600468.SH')
    print(f"结果: {quote}")
    if quote:
        print(f"  code: {quote.code}")
        print(f"  name: {quote.name}")
        print(f"  price: {quote.last_price}")
        print(f"  amount: {quote.amount}")
else:
    print("TQ未连接")