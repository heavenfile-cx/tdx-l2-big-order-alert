# -*- coding: utf-8 -*-
import os
import sys
import json

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

from tqcenter import tq

tq._initialized = False
tq.run_id = -1
tq.initialize(__file__)

print("=" * 60)
print("检查快照数据格式")
print("=" * 60)

code = "002625.SZ"
snapshot = tq.get_market_snapshot(code)
print(f"\n快照数据类型: {type(snapshot)}")
print(f"快照数据内容:")
if snapshot:
    for key, value in dict(snapshot).items():
        print(f"  {key}: {value}")

print("\n" + "=" * 60)
print("检查逐笔数据格式")
print("=" * 60)

ticks = tq.get_history_ticks(code, count=5)
if ticks:
    for i, tick in enumerate(ticks):
        print(f"\nTick {i+1}:")
        for key, value in dict(tick).items():
            print(f"  {key}: {value}")

tq.close()
