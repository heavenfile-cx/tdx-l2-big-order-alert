#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据生成器 - 用于消费业务测试

使用方法:
    python test_data_generator.py

功能:
    生成模拟预警信号、快照数据和板块数据，写入共享文件存储
"""

import sys
import time
import random

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_storage import AlertSignal, SnapshotData, get_shared_storage


STOCK_LIST = [
    ("000001.SZ", "平安银行"),
    ("000002.SZ", "万科A"),
    ("600000.SH", "浦发银行"),
    ("600036.SH", "招商银行"),
    ("002370.SZ", "亚太股份"),
    ("002625.SZ", "光启技术"),
    ("300750.SZ", "宁德时代"),
    ("600519.SH", "贵州茅台"),
]

TEST_BLOCKS = {
    "电力": ["000001.SZ", "600000.SH", "002370.SZ"],
    "新能源": ["300750.SZ", "002625.SZ"],
    "银行": ["000001.SZ", "600000.SH", "600036.SH"],
    "白酒": ["600519.SH"],
    "房地产": ["000002.SZ"],
    "策略自选": ["000001.SZ", "000002.SZ", "600000.SH", "600036.SH"],
    "持仓": ["000001.SZ", "600036.SH"],
}


def generate_test_alert(code: str, name: str) -> AlertSignal:
    direction = random.choice([1, 2])
    price = round(random.uniform(10, 100), 2)
    volume = random.randint(100000, 1000000)
    amount = round(price * volume, 2)
    
    return AlertSignal(
        code=code,
        alert_type="BIG BUY" if direction == 1 else "BIG SELL",
        price=price,
        volume=volume,
        amount=amount,
        timestamp=time.time(),
        stock_name=name,
        direction=direction,
        bid_price1=round(price * 0.999, 2),
        ask_price1=round(price * 1.001, 2),
        last_price=price
    )


def generate_test_snapshot(code: str, name: str) -> SnapshotData:
    price = round(random.uniform(10, 100), 2)
    
    return SnapshotData(
        code=code,
        name=name,
        last_price=price,
        open=round(price * random.uniform(0.98, 1.02), 2),
        high=round(price * random.uniform(1.0, 1.05), 2),
        low=round(price * random.uniform(0.95, 1.0), 2),
        volume=random.randint(1000000, 10000000),
        amount=random.uniform(10000000, 100000000),
        bid_price1=round(price * 0.999, 2),
        bid_volume1=random.randint(1000, 10000),
        ask_price1=round(price * 1.001, 2),
        ask_volume1=random.randint(1000, 10000),
        timestamp=time.time(),
        up_limit=round(price * 1.1, 2),
        down_limit=round(price * 0.9, 2)
    )


def main():
    print("=" * 60)
    print("测试数据生成器")
    print("=" * 60)
    
    storage = get_shared_storage()
    
    print("\n[信息] 连接共享存储成功")
    print(f"[信息] 当前预警数量: {len(storage.get_alerts())}")
    print(f"[信息] 当前快照数量: {len(storage.get_snapshots())}")
    print(f"[信息] 当前板块数量: {len(storage.get_blocks())}")
    
    print("\n[1/3] 生成板块数据...")
    storage.update_blocks(TEST_BLOCKS)
    print(f"    板块数据已保存: {len(TEST_BLOCKS)} 个板块")
    
    print("\n[2/3] 生成预警和快照数据...")
    for i, (code, name) in enumerate(STOCK_LIST):
        alert = generate_test_alert(code, name)
        storage.add_alert(alert)
        
        direction = "买入" if alert.direction == 1 else "卖出"
        print(f"    [{i+1}] {alert.alert_type} {code} {name}")
        print(f"        方向: {direction}, 价格: {alert.price}, 金额: {alert.amount/10000:.2f}万")
        
        snapshot = generate_test_snapshot(code, name)
        storage.update_snapshot(code, snapshot)
        
        time.sleep(0.1)
    
    print("\n[3/3] 更新服务器状态...")
    storage.update_status({
        "running": True,
        "mode": "test",
        "uptime": 0,
        "stocks_count": len(STOCK_LIST),
        "total_alerts": len(STOCK_LIST),
        "total_snapshots": len(STOCK_LIST),
    })
    
    print("\n" + "=" * 60)
    print("测试数据生成完成!")
    print("=" * 60)
    print(f"预警总数: {len(storage.get_alerts())}")
    print(f"快照总数: {len(storage.get_snapshots())}")
    print(f"板块总数: {len(storage.get_blocks())}")
    print(f"\n共享文件位置: data/shared/")
    print("  - alerts.json")
    print("  - snapshots.json")
    print("  - blocks.json")
    print("  - status.json")
    print("\n消费业务可以开始读取数据了")


if __name__ == "__main__":
    main()
