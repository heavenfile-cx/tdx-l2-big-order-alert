#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试大单预警系统 - 完整流程测试
"""

import sys
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import (
    TDXUnifiedServer,
    get_consumer_api,
    ConsumerAPI
)


def test_full_system():
    print("=" * 60)
    print("大单预警系统 - 完整流程测试")
    print("=" * 60)

    print("\n[1] 启动数据服务器...")
    server = TDXUnifiedServer()
    print(f"    服务器状态: {server.data_mode.value}")
    print(f"    监控股票: {server.monitor_stocks}")
    server.start()
    time.sleep(2)

    print("\n[2] 消费业务连接ConsumerAPI...")
    api = get_consumer_api()
    if not api:
        print("    ✗ ConsumerAPI获取失败")
        server.stop()
        return False
    print("    ✓ ConsumerAPI连接成功")

    print("\n[3] 查询股票行情...")
    stocks = server.monitor_stocks
    quotes = api.get_batch_quotes(stocks)
    print(f"    查询结果: {len(quotes)} 只股票")

    print("\n" + "=" * 60)
    print("股票行情及板块信息")
    print("=" * 60)

    for code in stocks:
        quote = quotes.get(code)
        if quote:
            blocks = quote.get('blocks', [])
            print(f"\n{code} {quote.get('name', '')}:")
            print(f"  最新价: {quote.get('last_price', 0)}")
            print(f"  成交量: {quote.get('volume', 0):,}")
            print(f"  成交额: {quote.get('amount', 0):,.2f}")
            print(f"  所属板块: {blocks}")
            print(f"  数据源: {quote.get('source', 'UNKNOWN')}")

    print("\n" + "=" * 60)
    print("板块监控 - 按配置监控板块自动发现股票")
    print("=" * 60)

    monitored_blocks = ["GN880609", "GN880958"]
    print(f"\n监控板块配置: {monitored_blocks}")

    stocks_in_monitored_blocks = {}
    for code, quote in quotes.items():
        if quote:
            quote_blocks = set(quote.get('blocks', []))
            matched_blocks = quote_blocks.intersection(monitored_blocks)
            if matched_blocks:
                stocks_in_monitored_blocks[code] = {
                    'name': quote.get('name'),
                    'price': quote.get('last_price'),
                    'matched_blocks': list(matched_blocks)
                }

    print(f"\n自动发现属于监控板块的股票:")
    for code, info in stocks_in_monitored_blocks.items():
        print(f"  ✓ {code} {info['name']} - 匹配板块: {info['matched_blocks']}")

    print(f"\n自动加入监控的股票: {list(stocks_in_monitored_blocks.keys())}")

    print("\n" + "=" * 60)
    print("大单检测逻辑")
    print("=" * 60)

    big_order_threshold = 500000
    print(f"\n大单阈值: {big_order_threshold:,}元")

    for code, info in stocks_in_monitored_blocks.items():
        quote = quotes.get(code)
        amount = quote.get('amount', 0)
        is_big_order = amount >= big_order_threshold
        status = "✓ 触发预警" if is_big_order else "✗ 未达标"
        print(f"  {code} 成交额:{amount:,.0f}元 {status}")

    print("\n" + "=" * 60)
    print("测试完成 - 消费业务接入正常")
    print("=" * 60)

    server.stop()
    return True


if __name__ == "__main__":
    test_full_system()