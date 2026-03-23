#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从通达信自选股板块读取股票并添加到 Redis"""

import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

print("=" * 60)
print("从通达信自选股读取股票")
print("=" * 60)

# 通达信自选股文件路径
zxg_file = r"D:\new_tdx64\T0002\blocknew\ZXG.blk"

if not os.path.exists(zxg_file):
    print(f"❌ 自选股文件不存在：{zxg_file}")
    input("\n按回车退出...")
    sys.exit(1)

# 读取自选股
print(f"\n读取自选股文件：{zxg_file}")
stocks = []

try:
    with open(zxg_file, 'rb') as f:
        data = f.read()
        # 通达信板块文件格式：每 7 字节一个股票代码
        for i in range(0, len(data), 7):
            if i + 7 <= len(data):
                code = data[i:i+6].decode('gbk', errors='ignore').strip()
                if code and code.isalnum():
                    # 判断市场
                    if code.startswith('6'):
                        full_code = f"{code}.SH"
                    elif code.startswith('0') or code.startswith('1'):
                        full_code = f"{code}.SZ"
                    elif code.startswith('8'):
                        # 港股
                        full_code = f"{code}.HK"
                    elif code.startswith('01'):
                        # 港股（6 位代码）
                        full_code = f"{code}.HK"
                    else:
                        full_code = code
                    
                    stocks.append(full_code)
    
    print(f"✅ 读取到 {len(stocks)} 只股票:")
    for s in stocks[:10]:
        print(f"  - {s}")
    if len(stocks) > 10:
        print(f"  ... 还有 {len(stocks)-10} 只")
    
except Exception as e:
    print(f"❌ 读取失败：{e}")
    input("\n按回车退出...")
    sys.exit(1)

# 添加到 Redis
print("\n添加到 Redis...")
redis_client = RedisClient()

for stock in stocks:
    redis_client.client.sadd("monitor:stocks", stock)

# 验证
final_stocks = redis_client.get_monitor_stocks()
print(f"\n✅ Redis 中现在有 {len(final_stocks)} 只监控股票:")
for s in final_stocks[:10]:
    print(f"  - {s}")
if len(final_stocks) > 10:
    print(f"  ... 还有 {len(final_stocks)-10} 只")

print("\n✅ 完成！")

input("\n按回车退出...")
