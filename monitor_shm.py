#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""监控共享内存写入状态"""

import sys
import time
import json
import mmap
import struct
from datetime import datetime

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import SharedMemoryBuffer, StockQuote

def monitor_shm():
    print("=" * 60)
    print("共享内存监控器")
    print("=" * 60)
    
    try:
        shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)
        print(f"共享内存连接成功")
    except Exception as e:
        print(f"共享内存连接失败: {e}")
        return
    
    test_codes = ["000001.SZ", "000002.SZ", "600000.SH", "600519.SH"]
    
    prev_versions = {}
    update_count = {}
    
    print(f"\n开始监控 {len(test_codes)} 只股票...")
    print("-" * 60)
    
    for i in range(60):
        now = datetime.now().strftime("%H:%M:%S")
        
        for code in test_codes:
            quote = shm.read_quote(code)
            if quote:
                prev_ver = prev_versions.get(code, 0)
                curr_ver = quote.version
                
                if curr_ver != prev_ver:
                    prev_versions[code] = curr_ver
                    update_count[code] = update_count.get(code, 0) + 1
                    
                    print(f"[{now}] {code} v={curr_ver} price={quote.last_price:.2f} "
                          f"vol={quote.volume} name={quote.name}")
        
        time.sleep(1)
    
    print("-" * 60)
    print("监控统计:")
    for code in test_codes:
        print(f"  {code}: 更新 {update_count.get(code, 0)} 次")
    
    shm.close()

if __name__ == "__main__":
    monitor_shm()
