#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
消费业务示例 - BS监控系统
展示如何导入并使用ConsumerAPI获取数据
"""

import sys
import time
import os

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import get_consumer_api


def bs_monitor_example():
    """
    BS监控系统示例
    消费业务只需导入ConsumerAPI，调用get_stock_quote()获取数据
    """
    print("=" * 60)
    print("BS监控系统 - 消费业务示例")
    print("=" * 60)

    api = get_consumer_api()
    if not api:
        print("错误: 无法获取ConsumerAPI，请确保服务器已启动")
        return

    print("\nConsumerAPI获取成功")
    print("开始监控...\n")

    monitor_stocks = ["000001.SZ", "600036.SH", "600519.SH", "000002.SZ"]

    try:
        while True:
            print(f"\n[{time.strftime('%H:%M:%S')}] 轮询数据:")
            print("-" * 50)

            for code in monitor_stocks:
                quote = api.get_stock_quote(code)

                if quote and quote.get('last_price', 0) > 0:
                    name = quote.get('name', code)
                    price = quote.get('last_price', 0)
                    volume = quote.get('volume', 0)
                    source = quote.get('source', 'unknown')

                    bid1 = quote.get('bid_price1', 0)
                    ask1 = quote.get('ask_price1', 0)

                    print(f"  {code} {name}:")
                    print(f"    价格: {price:.2f} (源:{source})")
                    print(f"    买卖盘: 买{bid1:.2f} / 卖{ask1:.2f}")
                    print(f"    成交量: {volume:,}")

                    ticks = api.get_history_ticks(code, count=3)
                    if ticks:
                        print(f"    最近逐笔:")
                        for tick in ticks[-3:]:
                            direction = "↑买" if tick.get('direction') == 1 else "↓卖" if tick.get('direction') == 2 else "?未知"
                            print(f"      {tick.get('time', '')} {tick.get('price', 0):.2f} {tick.get('volume', 0)} {direction}")
                else:
                    print(f"  {code}: 暂无数据")

            time.sleep(2)

    except KeyboardInterrupt:
        print("\n监控停止")


if __name__ == "__main__":
    bs_monitor_example()
