#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ConsumerAPI 测试脚本
验证消费业务能否从共享内存读取数据
"""

import sys
import time
import os

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import (
    TDXUnifiedServer,
    ConsumerAPI,
    get_consumer_api,
    DataMode,
    is_trading_time
)


def test_consumer_api():
    print("=" * 60)
    print("ConsumerAPI 测试")
    print("=" * 60)

    print(f"\n当前交易时段: {is_trading_time()}")
    print(f"数据模式: {DataMode.REAL.value if is_trading_time() else DataMode.MOCK.value}")

    server = TDXUnifiedServer()
    print(f"\n服务器状态: mode={server.data_mode.value}")
    print(f"监控股票: {server.monitor_stocks}")

    server.start()
    print("服务器已启动，等待数据写入...")

    time.sleep(2)

    api = get_consumer_api()
    if not api:
        print("错误: 无法获取ConsumerAPI实例")
        server.stop()
        return False

    print("\n" + "=" * 60)
    print("测试1: 获取单只股票行情")
    print("=" * 60)

    for code in server.monitor_stocks[:2]:
        quote = api.get_stock_quote(code)
        if quote:
            print(f"\n{code}:")
            print(f"  名称: {quote.get('name', 'N/A')}")
            print(f"  最新价: {quote.get('last_price', 0):.2f}")
            print(f"  开盘: {quote.get('open', 0):.2f}")
            print(f"  最高: {quote.get('high', 0):.2f}")
            print(f"  最低: {quote.get('low', 0):.2f}")
            print(f"  成交量: {quote.get('volume', 0):,}")
            print(f"  数据源: {quote.get('source', 'unknown')}")
            print(f"  所属板块: {quote.get('blocks', [])}")
            print(f"  时间戳: {quote.get('timestamp', 'N/A')}")
        else:
            print(f"\n{code}: 获取失败")

    print("\n" + "=" * 60)
    print("测试2: 批量获取股票行情")
    print("=" * 60)

    codes = server.monitor_stocks[:3]
    batch_result = api.get_batch_quotes(codes)
    for code, quote in batch_result.items():
        if quote:
            print(f"{code}: {quote.get('last_price', 0):.2f} ({quote.get('source', '?')})")
        else:
            print(f"{code}: 无数据")

    print("\n" + "=" * 60)
    print("测试3: 获取逐笔数据")
    print("=" * 60)

    code = server.monitor_stocks[0]
    ticks = api.get_history_ticks(code, count=5)
    print(f"\n{code} 最近{len(ticks)}条逐笔数据:")
    for i, tick in enumerate(ticks, 1):
        direction = "买" if tick.get('direction') == 1 else "卖" if tick.get('direction') == 2 else "?"
        print(f"  {i}. {tick.get('time', 'N/A')} | 价格:{tick.get('price', 0):.2f} | 成交量:{tick.get('volume', 0)} | 方向:{direction}")

    print("\n" + "=" * 60)
    print("测试4: 获取市场状态")
    print("=" * 60)

    status = api.get_market_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    print("\n" + "=" * 60)
    print("测试5: 多次轮询验证数据更新")
    print("=" * 60)

    code = server.monitor_stocks[0]
    prices = []
    for i in range(3):
        quote = api.get_stock_quote(code)
        if quote:
            price = quote.get('last_price', 0)
            prices.append(price)
            print(f"  第{i+1}次: {code} 价格 = {price:.2f}")
        time.sleep(0.5)

    if len(set(prices)) > 1:
        print("  ✓ 数据在更新")
    else:
        print("  注意: 数据未变化（可能处于模拟模式且时间间隔短）")

    server.stop()
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
    return True


if __name__ == "__main__":
    test_consumer_api()
