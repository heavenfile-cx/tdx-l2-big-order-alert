#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试fetch_quote在服务器环境中是否工作"""

import sys
sys.path.insert(0, '.')

from tdx_unified_server_with_consumer import TQDataFetcher, DataMode

print("创建 TQDataFetcher...")
fetcher = TQDataFetcher()
print(f"TQ连接状态: {fetcher.connected}")

if fetcher.connected:
    print("\n测试 fetch_quote('600468.SH'):")
    quote = fetcher.fetch_quote('600468.SH')
    print(f"返回结果: {quote}")

    if quote:
        print(f"  code: {quote.code}")
        print(f"  price: {quote.last_price}")
        print(f"  amount: {quote.amount}")
    else:
        print("  fetch_quote 返回 None!")

        # 手动测试 get_security_quotes
        print("\n手动测试 get_security_quotes:")
        market = 1  # 600468 是沪市
        code_num = '600468'
        print(f"  调用: get_security_quotes([({market}, '{code_num}')])")
        data = fetcher.tq.get_security_quotes([(market, code_num)])
        print(f"  结果: {data}")
else:
    print("TQ未连接")