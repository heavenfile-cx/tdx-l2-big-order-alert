#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试大单预警系统完整流程 - 触发预警并发送通知
"""

import sys
import time
import asyncio
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import (
    TDXUnifiedServer,
    get_consumer_api
)

from ddyj_single_file import (
    DDYJSystem,
    NotificationService,
    AlertEngine,
    StrategySignal,
    AlertType,
    Direction
)


def test_notification():
    print("=" * 60)
    print("测试：触发预警并发送通知")
    print("=" * 60)

    print("\n[1] 启动数据服务器...")
    server = TDXUnifiedServer()
    server.start()
    time.sleep(2)
    print("    ✓ 服务器已启动")

    print("\n[2] 创建并初始化预警系统...")
    system = DDYJSystem()

    async def init_and_run():
        if not await system.initialize():
            print("    ✗ 系统初始化失败")
            return False

        print("    ✓ 系统初始化成功")

        print("\n[3] 启动系统...")
        await system.start()
        print("    ✓ 系统已启动")

        print("\n[4] 等待数据处理...")
        await asyncio.sleep(5)

        print("\n[5] 检查预警统计...")
        stats = system.get_stats()
        print(f"    接收数据: {stats['data_received']}")
        print(f"    处理数据: {stats['data_processed']}")
        print(f"    生成预警: {stats['alerts_generated']}")
        print(f"    发送通知: {stats['notifications_sent']}")

        print("\n[6] 模拟触发一个大单预警...")
        test_signal = StrategySignal(
            stock_code="000001.SZ",
            stock_name="平安银行",
            signal_type="BUY",
            alert_type=AlertType.BIG_ORDER_BUY,
            direction=Direction.BUY,
            price=12.34,
            volume=100000,
            amount=12340000,
            trigger_time=datetime.now()
        )

        notification_service = system.notification_service
        if notification_service:
            await notification_service.send_notification(test_signal)
            print("    ✓ 测试预警已发送")

        await asyncio.sleep(2)

        print("\n[7] 关闭系统...")
        await system.shutdown()
        print("    ✓ 系统已关闭")

        return True

    from datetime import datetime
    result = asyncio.run(init_and_run())

    server.stop()
    print("\n" + "=" * 60)
    if result:
        print("测试完成")
    else:
        print("测试失败")
    print("=" * 60)

    return result


if __name__ == "__main__":
    test_notification()