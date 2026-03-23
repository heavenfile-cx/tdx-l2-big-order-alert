#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据提供者
支持从Redis读取或直接连接TQ
"""

import os
import sys

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

class DataProvider:
    def __init__(self, use_redis=True):
        self.use_redis = use_redis
        self.tq = None
        self.redis_reader = None
        self._init_provider()
    
    def _init_provider(self):
        if self.use_redis:
            try:
                from redis_client import RedisClient, StockDataReader
                self.redis_reader = StockDataReader(RedisClient())
                self._test_redis()
                print("[DataProvider] 使用Redis数据源")
                return
            except Exception as e:
                print(f"[DataProvider] Redis连接失败: {e}, 切换到TQ")
        
        self._init_tq()
    
    def _test_redis(self):
        if self.redis_reader:
            status = self.redis_reader.redis.get_system_status()
            if status != "running":
                print(f"[DataProvider] 警告: 数据采集服务未运行 (status={status})")
    
    def _init_tq(self):
        try:
            from tqcenter import tq
            result = tq.initialize(__file__)
            if result is None or result >= 0:
                self.tq = tq
                print("[DataProvider] TQ初始化成功")
            else:
                print(f"[DataProvider] TQ初始化返回: {result}")
        except Exception as e:
            print(f"[DataProvider] TQ初始化失败: {e}")
    
    def get_market_snapshot(self, code):
        if self.redis_reader:
            return self.redis_reader.get_market_snapshot(code)
        elif self.tq:
            return self.tq.get_market_snapshot(code)
        return None
    
    def get_history_ticks(self, code, count=10):
        if self.redis_reader:
            return self.redis_reader.get_history_ticks(code, count)
        elif self.tq:
            return self.tq.get_history_ticks(code, count=count)
        return []
    
    def is_tracked(self, code):
        if self.redis_reader:
            return self.redis_reader.is_stock_tracked(code)
        return True
    
    @property
    def is_redis_mode(self):
        return self.redis_reader is not None
    
    @property
    def is_tq_mode(self):
        return self.tq is not None


def get_data_provider(use_redis=True):
    return DataProvider(use_redis=use_redis)


if __name__ == "__main__":
    print("测试数据提供者...")
    
    print("\n--- 测试Redis模式 ---")
    provider = DataProvider(use_redis=True)
    print(f"模式: {'Redis' if provider.is_redis_mode else 'TQ'}")
    
    if provider.is_redis_mode:
        stocks = provider.redis_reader.redis.get_monitor_stocks()
        print(f"监控股票: {len(stocks)}")
        if stocks:
            snapshot = provider.get_market_snapshot(stocks[0])
            print(f"示例数据: {snapshot}")
    
    print("\n--- 测试TQ模式 ---")
    provider2 = DataProvider(use_redis=False)
    print(f"模式: {'Redis' if provider2.is_redis_mode else 'TQ'}")
