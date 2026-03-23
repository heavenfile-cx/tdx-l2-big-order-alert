#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L2逐笔数据消费业务测试 - 大单预警模拟

功能：检测单笔或连续多笔主动买入/卖出超过500万金额，且每笔>=上一笔

测试股票：
- 光启技术 (002625.SZ)
- 亚太药业 (002370.SZ)
"""

import sys
import time
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import init_consumer_only


STOCKS = ["002625.SZ", "002370.SZ"]
AMOUNT_THRESHOLD = 5000000


def check_alert(ticks):
    if not ticks:
        return None

    print(f"\n{'='*60}")
    print(f"检查 {len(ticks)} 条逐笔数据...")
    print(f"{'='*60}")

    all_alerts = []

    for i in range(len(ticks)):
        if ticks[i]['direction'] == 0:
            continue

        consecutive = [ticks[i]]
        base_amount = ticks[i]['price'] * ticks[i]['volume']

        if base_amount >= AMOUNT_THRESHOLD // 3:
            for j in range(i + 1, len(ticks)):
                if ticks[j]['direction'] != ticks[i]['direction']:
                    break
                curr_amount = ticks[j]['price'] * ticks[j]['volume']
                prev_amount = consecutive[-1]['price'] * consecutive[-1]['volume']

                if curr_amount >= prev_amount:
                    consecutive.append(ticks[j])
                else:
                    break

        if len(consecutive) >= 2:
            total = sum(t['price'] * t['volume'] for t in consecutive)
            if total > AMOUNT_THRESHOLD:
                direction_name = "买入" if consecutive[0]['direction'] == 1 else "卖出"
                alert_msg = f"【{direction_name}预警】连续{len(consecutive)}笔，合计{total:,.0f}元 > 500万！"
                all_alerts.append(alert_msg)
                for k, t in enumerate(consecutive):
                    amt = t['price'] * t['volume']
                    all_alerts.append(f"  第{k+1}笔: {amt:,.0f}元 (价格:{t['price']:.2f})")

    return all_alerts


def main():
    print("=" * 60)
    print("L2逐笔数据消费业务测试 - 大单预警")
    print("=" * 60)
    print(f"监控股票: {STOCKS}")
    print(f"预警阈值: 单笔 >= {AMOUNT_THRESHOLD:,} 元 (500万)")
    print(f"连续大单条件: 每笔 >= 上一笔")
    print("=" * 60)

    api = init_consumer_only()
    if not api:
        print("错误: 无法连接数据服务器")
        return

    print("\n已连接数据服务器，开始监控...\n")

    try:
        while True:
            for code in STOCKS:
                print(f"\n{'='*60}")
                print(f"获取 {code} 最新逐笔数据...")
                print(f"{'='*60}")

                ticks = api.get_history_ticks(code, count=20)
                if not ticks:
                    print("  暂无数据")
                    continue

                quote = api.get_stock_quote(code)
                if quote:
                    print(f"当前价: {quote['last_price']} | 数据源: {quote['source']}")

                alerts = check_alert(ticks)
                if alerts:
                    print("\n" + "!" * 40)
                    print("预 警 信 息")
                    print("!" * 40)
                    for alert in alerts:
                        print(f"  ⚠️  {alert}")
                    print("!" * 40)
                else:
                    print("\n无预警")

            print(f"\n[{time.strftime('%H:%M:%S')}] 轮询完成，等待5秒...")
            time.sleep(5)

    except KeyboardInterrupt:
        print("\n监控停止")


if __name__ == "__main__":
    main()
