#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试get_all_stocks卡在哪里"""

import sys
import time
sys.path.insert(0, '.')

print("测试 get_all_stocks...")

from pytdx.hq import TdxHq_API

api = TdxHq_API(auto_retry=True, raise_exception=False)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # 测试SZ市场
    print("\n1. 获取深市股票 (market=0):")
    start = time.time()
    for page in range(5):
        data = api.get_security_list(0, page)
        print(f"  page {page}: {len(data) if data else 0} 条")
        if not data or len(data) < 100:
            break
    print(f"  耗时: {time.time() - start:.1f}秒")

    # 测试SH市场
    print("\n2. 获取沪市股票 (market=1):")
    start = time.time()
    data = api.get_security_list(1, 0)
    print(f"  page 0: {len(data) if data else 0} 条")
    print(f"  耗时: {time.time() - start:.1f}秒")

    api.disconnect()
else:
    print("连接失败!")