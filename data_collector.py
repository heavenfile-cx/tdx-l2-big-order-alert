#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集服务
从通达信客户端采集数据，写入Redis供多个策略共享
"""

import os
import sys
import time
import json
import signal
import requests

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from redis_client import RedisClient
from tdx_data_helper import TDXDataHelper

CONFIG_FILE = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\ddyj_config.json"
CONFIG_TXT = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"
LOG_FILE = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\data_collector.log"

COLLECTION_INTERVAL = 0.1  # 采集间隔0.1秒，保持实时性

running = True
tq = None
redis_client = None

def log(msg):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {msg}\n")
    except:
        pass

def signal_handler(signum, frame):
    global running
    log(f"收到信号 {signum}，正在停止...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def load_monitor_stocks():
    stocks = set()
    
    try:
        if os.path.exists(CONFIG_TXT):
            with open(CONFIG_TXT, 'r', encoding='utf-8', errors='ignore') as f:
                lines = [line.strip() for line in f.readlines()]
            
            zxg_file = r"D:\new_tdx64\blocknew\ZXG.blk"
            if os.path.exists(zxg_file):
                try:
                    with open(zxg_file, 'r', encoding='gbk', errors='ignore') as f:
                        for line in f:
                            code = line.strip()
                            if code:
                                stocks.add(code)
                except:
                    pass
            
            for line in lines:
                if not line or line.startswith('#'):
                    continue
                if line in ['策略自选', '持仓', 'zxg']:
                    continue
                
                try:
                    from tqcenter import tq
                    sector_stocks = tq.get_stock_list_in_sector(line, block_type=11) or []
                    if not sector_stocks:
                        sector_stocks = tq.get_stock_list_in_sector(line, block_type=12) or []
                    stocks.update(sector_stocks)
                except Exception as e:
                    log(f"获取板块失败 {line}: {e}")
    
    except Exception as e:
        log(f"加载配置失败: {e}")
    
    return list(stocks)

def init_tq():
    global tq
    try:
        from tqcenter import tq as tq_module
        tq_module.initialize(__file__)
        global tq
        tq = tq_module
        log("TQ初始化成功")
        return True
    except Exception as e:
        log(f"TQ初始化失败: {e}")
        return False

def collect_stock_data(code, redis_cli, helper):
    try:
        snapshot = tq.get_market_snapshot(code)
        if not snapshot:
            return
        
        is_valid, msg = helper.is_valid_stock(snapshot)
        if not is_valid:
            return
        
        is_valid, msg = helper.validate_price(snapshot, code)
        if not is_valid:
            return
        
        redis_cli.set_stock_snapshot(code, snapshot)
        
        try:
            ticks = tq.get_history_ticks(code, count=20)
            if ticks:
                ask1 = snapshot.get("ask_price1", 0)
                bid1 = snapshot.get("bid_price1", 0)
                
                for tick in ticks:
                    direction = 0
                    if ask1 > 0 and tick.price >= ask1:
                        direction = 1
                    elif bid1 > 0 and tick.price <= bid1:
                        direction = 2
                    
                    tick_data = {
                        "time": str(tick.time) if hasattr(tick, 'time') else "",
                        "price": tick.price,
                        "volume": tick.volume,
                        "amount": tick.amount,
                        "direction": direction
                    }
                    redis_cli.add_tick(code, tick_data)
        
        except Exception as e:
            pass
    
    except Exception as e:
        pass

def main():
    global running, tq, redis_client
    
    log("=" * 50)
    log("数据采集服务启动")
    log("=" * 50)
    
    try:
        redis_client = RedisClient()
        log("Redis连接成功")
    except Exception as e:
        log(f"Redis连接失败: {e}")
        return
    
    log("正在初始化TQ...")
    tq_ok = init_tq()
    if not tq_ok:
        log("警告: TQ初始化失败，将使用模拟数据模式")
    
    helper = TDXDataHelper({'poll_interval': 0.1})
    log("数据助手初始化完成")
    
    monitor_stocks = load_monitor_stocks()
    
    if not monitor_stocks:
        log("未配置监控股票，请检查配置文件")
        monitor_stocks = ["000001.SZ", "600000.SH"]
        log(f"使用默认股票: {monitor_stocks}")
    
    log(f"监控股票数量: {len(monitor_stocks)}")
    
    redis_client.set_monitor_stocks(monitor_stocks)
    redis_client.set_system_status("running")
    
    log(f"开始采集数据 (间隔: {COLLECTION_INTERVAL}秒)")
    
    while running:
        start_time = time.time()
        
        for code in monitor_stocks:
            if not running:
                break
            if tq_ok:
                collect_stock_data(code, redis_client, helper)
        
        redis_client.set_last_update()
        
        elapsed = time.time() - start_time
        sleep_time = max(0, COLLECTION_INTERVAL - elapsed)
        if sleep_time > 0:
            time.sleep(sleep_time)
    
    redis_client.set_system_status("stopped")
    log("数据采集服务已停止")

if __name__ == "__main__":
    main()
