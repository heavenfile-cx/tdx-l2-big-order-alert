#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试大单预警系统 - 模拟交易时段
"""

import sys
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

import tdx_unified_server_with_consumer as tdx_module

tdx_module.is_trading_time = lambda: True
tdx_module.DataMode.REAL = tdx_module.DataMode.MOCK

from tdx_unified_server_with_consumer import (
    TDXUnifiedServer,
    get_consumer_api,
    ConsumerAPI
)


def test_full_system():
    print("=" * 60)
    print("大单预警系统 - 模拟交易时段测试")
    print("=" * 60)

    print("\n[启动服务器]")
    server = TDXUnifiedServer()
    server.start()
    time.sleep(2)

    print("\n[获取ConsumerAPI]")
    api = get_consumer_api()
    if not api:
        print("✗ ConsumerAPI获取失败")
        server.stop()
        return False

    print("✓ ConsumerAPI获取成功")

    print("\n[查询监控股票]")
    stocks = server.monitor_stocks
    print(f"监控股票: {stocks}")

    quotes = api.get_batch_quotes(stocks)
    print(f"\n批量查询结果: {len(quotes)} 只股票")

    print("\n" + "=" * 60)
    print("股票行情及板块信息")
    print("=" * 60)

    for code in stocks:
        quote = quotes.get(code)
        if quote:
            blocks = quote.get('blocks', [])
            block_names = []
            if hasattr(server, 'block_loader') and server.block_loader:
                for b in blocks:
                    name = server.block_loader.get_block_name(b)
                    if name:
                        block_names.append(f"{b}({name})")
                    else:
                        block_names.append(b)
            else:
                block_names = blocks

            print(f"\n{code} {quote.get('name', '')}:")
            print(f"  价格: {quote.get('last_price', 0)}")
            print(f"  成交量: {quote.get('volume', 0):,}")
            print(f"  成交额: {quote.get('amount', 0):,.2f}")
            print(f"  板块: {block_names if block_names else blocks}")
            print(f"  数据源: {quote.get('source', 'UNKNOWN')}")

    print("\n" + "=" * 60)
    print("验证板块监控功能")
    print("=" * 60)

    monitored_blocks = ["GN880609", "GN880958"]
    print(f"\n配置监控的板块: {monitored_blocks}")

    stocks_in_blocks = set()
    for code, quote in quotes.items():
        if quote:
            quote_blocks = quote.get('blocks', [])
            for mb in monitored_blocks:
                if mb in quote_blocks:
                    stocks_in_blocks.add(code)
                    print(f"  ✓ {code} 属于板块 {mb}")

    print(f"\n自动发现应监控的股票: {stocks_in_blocks}")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

    server.stop()
    return True


if __name__ == "__main__":
    test_full_system()