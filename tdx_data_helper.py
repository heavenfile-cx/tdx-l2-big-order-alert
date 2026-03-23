# 通达信数据处理工具类
import time
import json
import os
import threading
from collections import deque
from datetime import datetime

class TDXDataHelper:
    def __init__(self, config=None):
        self.config = config or {}
        
        self.poll_interval = self.config.get('poll_interval', 0.1)
        self.retry_times = self.config.get('retry_times', 3)
        self.retry_interval = self.config.get('retry_interval', 1)
        
        self.stock_cache = {}
        self.last_snapshot = {}
        self.tick_buffer = deque(maxlen=1000)
        self.memory_cache = {}
        self.lock = threading.Lock()
        
        self.error_log = []
        
    def format_stock_code(self, code):
        """股票代码格式转换"""
        code = str(code).strip().upper()
        
        if '.' in code:
            return code
        
        if code.startswith('SH') or code.startswith('SZ'):
            return code.lower()
        
        if len(code) == 6:
            if code.startswith('6'):
                return f"{code}.SH"
            else:
                return f"{code}.SZ"
        
        return code
    
    def is_valid_stock(self, snapshot):
        """检查股票是否有效"""
        if not snapshot:
            return False, "快照为空"
        
        last_price = snapshot.get('last_price', 0)
        if last_price <= 0:
            return False, "价格无效"
        
        volume = snapshot.get('volume', 0)
        if volume < 0:
            return False, "成交量为负"
        
        return True, "有效"
    
    def validate_price(self, snapshot, code):
        """验证价格是否异常"""
        try:
            last_price = snapshot.get('last_price', 0)
            up_limit = snapshot.get('up_limit', 0)
            down_limit = snapshot.get('down_limit', 0)
            
            if up_limit > 0 and last_price > up_limit * 1.1:
                return False, f"价格超过涨停价: {last_price} > {up_limit}"
            
            if down_limit > 0 and last_price < down_limit * 0.9:
                return False, f"价格低于跌停价: {last_price} < {down_limit}"
            
            if last_price <= 0:
                return False, "价格<=0"
            
            return True, "价格正常"
            
        except Exception as e:
            return False, f"价格验证异常: {e}"
    
    def smooth_price(self, code, current_price, last_price):
        """价格平滑处理"""
        if last_price is None or last_price == 0:
            return current_price
        
        if last_price == 0:
            return current_price
        
        change_pct = abs(current_price - last_price) / last_price
        
        if change_pct > 0.1:
            return last_price
        
        return current_price
    
    def calculate_tick_from_snapshot(self, code, current_snapshot):
        """通过快照差值计算Tick数据"""
        try:
            if code not in self.last_snapshot:
                self.last_snapshot[code] = current_snapshot
                return None
            
            last_snap = self.last_snapshot[code]
            self.last_snapshot[code] = current_snapshot
            
            current_vol = current_snapshot.get('volume', 0)
            last_vol = last_snap.get('volume', 0)
            
            current_amount = current_snapshot.get('amount', 0)
            last_amount = last_snap.get('amount', 0)
            
            vol_change = current_vol - last_vol
            amount_change = current_amount - last_amount
            
            if vol_change <= 0:
                return None
            
            if amount_change <= 0:
                avg_price = current_snapshot.get('avg_price', 0)
                if avg_price > 0:
                    amount_change = avg_price * vol_change
                else:
                    amount_change = current_snapshot.get('last_price', 0) * vol_change
            
            current_price = current_snapshot.get('last_price', 0)
            last_price = last_snap.get('last_price', 0)
            
            ask1 = current_snapshot.get('ask_price1', 0)
            bid1 = current_snapshot.get('bid_price1', 0)
            
            direction = 0
            if ask1 > 0 and current_price >= ask1:
                direction = 1
            elif bid1 > 0 and current_price <= bid1:
                direction = 2
            
            tick = {
                'code': code,
                'time': datetime.now().strftime('%H:%M:%S.%f')[:-3],
                'price': current_price,
                'volume': vol_change,
                'turnover': amount_change,
                'direction': direction,
                'side': '买' if direction == 1 else '卖' if direction == 2 else '中性',
                'snapshot': current_snapshot
            }
            
            return tick
            
        except Exception as e:
            self.log_error(f"计算Tick失败 {code}: {e}")
            return None
    
    def process_snapshot(self, code, snapshot):
        """处理快照数据"""
        is_valid, msg = self.is_valid_stock(snapshot)
        if not is_valid:
            return None
        
        is_valid, msg = self.validate_price(snapshot, code)
        if not is_valid:
            self.log_error(f"价格异常 {code}: {msg}")
            return None
        
        tick = self.calculate_tick_from_snapshot(code, snapshot)
        
        return tick
    
    def get_cached_data(self, key):
        """从内存缓存获取数据"""
        with self.lock:
            if key in self.memory_cache:
                data, timestamp = self.memory_cache[key]
                if time.time() - timestamp < 60:
                    return data
        return None
    
    def set_cached_data(self, key, data):
        """设置内存缓存"""
        with self.lock:
            self.memory_cache[key] = (data, time.time())
    
    def log_error(self, msg):
        """记录错误日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_msg = f"[{timestamp}] {msg}"
        self.error_log.append(log_msg)
        
        if len(self.error_log) > 100:
            self.error_log = self.error_log[-50:]
    
    def get_error_log(self):
        """获取错误日志"""
        return self.error_log[-20:]
    
    def retry_call(self, func, *args, **kwargs):
        """带重试的函数调用"""
        for i in range(self.retry_times):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if i < self.retry_times - 1:
                    time.sleep(self.retry_interval)
                else:
                    self.log_error(f"函数调用失败: {func.__name__}, 错误: {e}")
                    raise
    
    def cleanup_cache(self):
        """清理过期缓存"""
        with self.lock:
            current_time = time.time()
            expired_keys = []
            for key, (data, timestamp) in self.memory_cache.items():
                if current_time - timestamp > 300:
                    expired_keys.append(key)
            for key in expired_keys:
                del self.memory_cache[key]


class StockPoolManager:
    def __init__(self):
        self.pool = set()
        self.lock = threading.Lock()
    
    def set_pool(self, stocks):
        """设置股票池"""
        with self.lock:
            self.pool = set(stocks)
    
    def add_stock(self, code):
        """添加股票"""
        with self.lock:
            self.pool.add(code)
    
    def remove_stock(self, code):
        """移除股票"""
        with self.lock:
            self.pool.discard(code)
    
    def is_in_pool(self, code):
        """检查股票是否在池中"""
        with self.lock:
            return code in self.pool
    
    def filter_pool(self, stocks):
        """过滤股票池"""
        with self.lock:
            return [s for s in stocks if s in self.pool]


def create_data_helper(config=None):
    """创建数据处理helper实例"""
    return TDXDataHelper(config)


def test_data_helper():
    """测试数据处理helper"""
    helper = TDXDataHelper({'poll_interval': 0.1})
    
    print("测试股票代码格式转换:")
    print(f"  600000 -> {helper.format_stock_code('600000')}")
    print(f"  600000.SH -> {helper.format_stock_code('600000.SH')}")
    print(f"  sh600000 -> {helper.format_stock_code('sh600000')}")
    
    print("\n测试价格验证:")
    snapshot = {'last_price': 10.5, 'up_limit': 11.5, 'down_limit': 9.5, 'volume': 10000}
    is_valid, msg = helper.validate_price(snapshot, '000001.SZ')
    print(f"  正常价格: {msg}")
    
    snapshot = {'last_price': 15.0, 'up_limit': 11.5, 'down_limit': 9.5}
    is_valid, msg = helper.validate_price(snapshot, '000001.SZ')
    print(f"  异常价格: {msg}")
    
    print("\n测试价格平滑:")
    print(f"  10.0 -> 10.1 (变化<10%): {helper.smooth_price('000001.SZ', 10.1, 10.0)}")
    print(f"  10.0 -> 15.0 (变化>10%): {helper.smooth_price('000001.SZ', 15.0, 10.0)}")
    
    print("\n数据处理Helper创建成功!")


if __name__ == '__main__':
    test_data_helper()
