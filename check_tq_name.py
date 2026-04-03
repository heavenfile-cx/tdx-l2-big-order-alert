#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 TQ 返回的快照是否包含名称"""
import os, sys
os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

from tqcenter import tq
tq.initialize(__file__)

for code in ["300364.SZ", "002531.SZ"]:
    snap = tq.get_market_snapshot(code)
    if snap:
        print(f"{code}: name={snap.get('name','')}, stock_name={snap.get('stock_name','')}")
    else:
        print(f"{code}: 无数据")