#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试大单预警系统连接ConsumerAPI
"""

import sys
import asyncio
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import (
    TDXUnifiedServer,
    get_consumer_api,
    ConsumerAPI
)


def test_connection():
    print("=" * 60)
    print("测试1: 直接获取ConsumerAPI实例")
    print("=" * 60)

    api = get_consumer_api()
    if api:
        print("✓ ConsumerAPI实例获取成功")
        print(f"  实例类型: {type(api)}")
    else:
        print("✗ ConsumerAPI实例获取失败 (服务器未运行)")

    print()
    print("=" * 60)
    print("测试2: 启动服务器并获取API")
    print("=" * 60)

    server = TDXUnifiedServer()
    print(f"服务器配置: {server.config.get('shared_memory_name')}")
    print(f"监控股票: {server.monitor_stocks}")

    server.start()
    print("服务器已启动，等待数据...")

    import time
    time.sleep(2)

    api = get_consumer_api()
    if not api:
        print("✗ 无法获取ConsumerAPI实例")
        server.stop()
        return False

    print("✓ ConsumerAPI实例获取成功")

    print()
    print("=" * 60)
    print("测试3: 查询股票数据")
    print("=" * 60)

    for code in server.monitor_stocks[:2]:
        quote = api.get_stock_quote(code)
        if quote:
            print(f"\n{code}:")
            print(f"  名称: {quote.get('name', 'N/A')}")
            print(f"  价格: {quote.get('last_price', 0)}")
            print(f"  板块: {quote.get('blocks', [])}")
        else:
            print(f"\n{code}: 无数据")

    print()
    print("=" * 60)
    print("测试4: 批量查询")
    print("=" * 60)

    quotes = api.get_batch_quotes(server.monitor_stocks)
    print(f"批量查询结果: {len(quotes)} 只股票")
    for code, quote in quotes.items():
        if quote:
            print(f"  {code}: {quote.get('last_price', 0)} | 板块: {quote.get('blocks', [])}")

    print()
    print("=" * 60)
    print("测试完成")
    print("=" * 60)

    server.stop()
    return True


if __name__ == "__main__":
    test_connection()