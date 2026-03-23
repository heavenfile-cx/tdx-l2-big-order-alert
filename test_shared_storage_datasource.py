#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试 SharedStorageDataSource"""

import sys
import time
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from ddyj_single_file import SharedStorageDataSource

print("=" * 60)
print("测试 SharedStorageDataSource")
print("=" * 60)

# 创建数据源
ds = SharedStorageDataSource()

# 连接
print("\n1. 连接测试...")
if ds.connect():
    print("   连接成功!")
else:
    print("   连接失败!")
    sys.exit(1)

# 设置订阅股票
test_stocks = {"600468.SH", "000001.SZ", "600036.SH"}
ds.set_subscribe_stocks(test_stocks)
print(f"\n2. 订阅股票: {test_stocks}")

# 注册回调
received_data = []
def on_realtime(data):
    print(f"   收到数据: {data['data']['code']} - 价格={data['data']['price']}")
    received_data.append(data)

ds.register_callback("stock_realtime", on_realtime)

# 启动读取循环
print("\n3. 启动读取循环 (3秒)...")
ds.start_reading_loop(interval=0.5)
time.sleep(3)

# 检查状态
print("\n4. 数据源状态:")
stats = ds.get_stats()
for k, v in stats.items():
    print(f"   {k}: {v}")

# 获取快照数据
print("\n5. SharedStorage快照数据:")
from shared_storage import get_shared_storage
storage = get_shared_storage()
snapshots = storage.get_snapshots()
print(f"   总共 {len(snapshots)} 只股票")
for code in test_stocks:
    if code in snapshots:
        s = snapshots[code]
        print(f"   {code}: {s.get('name', 'N/A')} - {s.get('last_price', 0)}")
    else:
        print(f"   {code}: 不在快照中")

ds.disconnect()
print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)