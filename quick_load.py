#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""快速读取自选股并添加到 Redis"""

import sys
import os
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient

# 读取自选股文件
zxg_file = r"D:\new_tdx64\T0002\blocknew\ZXG.blk"

print(f"读取：{zxg_file}")

if not os.path.exists(zxg_file):
    print(f"文件不存在！")
else:
    stocks = []
    with open(zxg_file, 'rb') as f:
        content = f.read()
        print(f"文件大小：{len(content)} 字节")
        
        # 每 7 字节一个股票代码
        for i in range(0, min(len(content), 70), 7):
            code_bytes = content[i:i+6]
            try:
                code = code_bytes.decode('gbk', errors='ignore')
                print(f"  原始：{code_bytes} -> 解码：{code}")
            except:
                pass

# 添加到 Redis
redis = RedisClient()
test_stocks = ["00700.HK", "01211.HK"]  # 腾讯、比亚迪
for s in test_stocks:
    redis.client.sadd("monitor:stocks", s)
    print(f"添加：{s}")

final = redis.get_monitor_stocks()
print(f"\nRedis 中有 {len(final)} 只股票:")
for s in final:
    print(f"  - {s}")
