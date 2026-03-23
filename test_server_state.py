#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查服务器状态"""

import sys
import time
sys.path.insert(0, '.')

from tdx_unified_server_with_consumer import TDXUnifiedServer, DataMode

print("创建服务器...")
server = TDXUnifiedServer()
print(f"data_mode: {server.data_mode}, type: {type(server.data_mode)}")
print(f"data_mode == DataMode.REAL: {server.data_mode == DataMode.REAL}")
print(f"data_mode.value: {server.data_mode.value}")
print(f"tq_fetcher: {server.tq_fetcher}")
print(f"monitor_stocks count: {len(server.monitor_stocks)}")
print(f"running: {server.running}")