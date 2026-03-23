#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试运行 TQ Data Service"""

import sys
import os

# 添加路径
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

print("=" * 60)
print("测试 TQ Data Service")
print("=" * 60)

# 测试 Redis 导入
print("\n1. 测试 Redis 导入...")
try:
    from redis_client import RedisClient
    print("✅ Redis 导入成功")
except Exception as e:
    print(f"❌ Redis 导入失败：{e}")
    input("按回车退出...")
    sys.exit(1)

# 测试 Redis 连接
print("\n2. 测试 Redis 连接...")
try:
    redis_client = RedisClient()
    print("✅ Redis 连接成功")
except Exception as e:
    print(f"❌ Redis 连接失败：{e}")
    input("按回车退出...")
    sys.exit(1)

# 测试 TQ 导入
print("\n3. 测试 TQ 导入...")
try:
    from tqcenter import tq
    print("✅ TQ 模块导入成功")
except Exception as e:
    print(f"❌ TQ 模块导入失败：{e}")
    # 不退出，继续测试

print("\n4. 判断交易时间...")
from datetime import datetime
now = datetime.now()
current_time = now.hour * 100 + now.minute
is_trading = False

if now.weekday() < 5:
    if 915 <= current_time <= 1130 or 1300 <= current_time <= 1500:
        is_trading = True
        print(f"✅ 当前是交易时间")
    else:
        print(f"⏰ 非交易时间 (当前：{current_time})")
else:
    print(f"⏰ 周末，非交易时间")

print("\n5. 加载监控股票...")
try:
    stocks = redis_client.get_monitor_stocks()
    if stocks:
        print(f"✅ 从 Redis 加载 {len(stocks)} 只股票")
        for s in stocks[:5]:
            print(f"   - {s}")
        if len(stocks) > 5:
            print(f"   ... 还有 {len(stocks)-5} 只")
    else:
        print(f"⚠️ Redis 中没有监控股票列表")
except Exception as e:
    print(f"❌ 加载股票失败：{e}")

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
print()
print("下一步：")
if is_trading:
    print("  当前是交易时间，可以初始化 TQ")
    print(f"  运行：python tq_data_service.py")
else:
    print("  当前是非交易时间，TQ 将等待到交易时间才初始化")
    print(f"  交易时间：周一到周五 9:15-11:30, 13:00-15:00")

input("\n按回车键退出...")
