# 通达信L2数据获取模块
# 其他策略可以直接复制使用
import time
import threading
from collections import deque

# ========== TDXDataHelper 数据处理类 ==========
class TDXDataHelper:
    def __init__(self, config=None):
        self.config = config or {}
        self.poll_interval = self.config.get('poll_interval', 0.1)
        self.stock_cache = {}
        self.last_snapshot = {}
        self.memory_cache = {}
        self.lock = threading.Lock()
        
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
                return False, f"价格超过涨停价"
            if down_limit > 0 and last_price < down_limit * 0.9:
                return False, f"价格低于跌停价"
            if last_price <= 0:
                return False, "价格<=0"
            return True, "价格正常"
        except Exception as e:
            return False, f"价格验证异常: {e}"
    
    def smooth_price(self, code, current_price, last_price):
        """价格平滑处理"""
        if last_price is None or last_price == 0:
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
            ask1 = current_snapshot.get('ask_price1', 0)
            bid1 = current_snapshot.get('bid_price1', 0)
            
            direction = 0
            if ask1 > 0 and current_price >= ask1:
                direction = 1
            elif bid1 > 0 and current_price <= bid1:
                direction = 2
            
            return {
                'code': code,
                'price': current_price,
                'volume': vol_change,
                'turnover': amount_change,
                'direction': direction,
                'side': '买' if direction == 1 else '卖' if direction == 2 else '中性',
                'snapshot': current_snapshot
            }
        except Exception as e:
            return None
    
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


# ========== L2数据轮询器 ==========
class L2DataPoller:
    def __init__(self, tq, config=None):
        self.tq = tq
        self.helper = TDXDataHelper(config)
        self.target_stocks = []
        self.last_volumes = {}
        self.callback = None
        self.running = False
        self.poll_interval = config.get('poll_interval', 0.1) if config else 0.1
        
    def set_stocks(self, stocks):
        """设置监控股票列表"""
        self.target_stocks = stocks
        
    def set_callback(self, callback):
        """设置回调函数"""
        self.callback = callback
        
    def start(self):
        """启动轮询"""
        self.running = True
        
    def stop(self):
        """停止轮询"""
        self.running = False
        
    def poll_once(self):
        """单次轮询"""
        if not self.running:
            return
            
        for code in self.target_stocks:
            try:
                snapshot = self.tq.get_market_snapshot(code)
                if not snapshot:
                    continue
                
                current_vol = snapshot.get("volume", 0)
                if current_vol == 0:
                    continue
                
                if code in self.last_volumes and current_vol > self.last_volumes[code]:
                    self.last_volumes[code] = current_vol
                    
                    is_valid, msg = self.helper.is_valid_stock(snapshot)
                    if not is_valid:
                        continue
                    
                    is_valid, msg = self.helper.validate_price(snapshot, code)
                    if not is_valid:
                        continue
                    
                    if self.callback:
                        self.callback(code, snapshot)
                
                if code not in self.last_volumes:
                    self.last_volumes[code] = current_vol
                    
            except Exception as e:
                pass
    
    def run_loop(self):
        """运行轮询循环"""
        while self.running:
            time.sleep(self.poll_interval)
            self.poll_once()


# ========== 快速使用示例 ==========
def get_l2_data_example():
    """
    其他策略快速使用示例:
    
    # 1. 初始化
    from tqcenter import tq
    tq.initialize(__file__)
    
    # 2. 创建数据处理helper
    helper = TDXDataHelper()
    
    # 3. 获取数据
    code = "000001.SZ"
    snapshot = tq.get_market_snapshot(code)
    ticks = tq.get_history_ticks(code, count=10)
    
    # 4. 判断主动买卖方向
    for tick in ticks:
        ask1 = snapshot.get("ask_price1", 0)
        bid1 = snapshot.get("bid_price1", 0)
        
        direction = 0
        if ask1 > 0 and tick.price >= ask1:
            direction = 1  # 主动买
        elif bid1 > 0 and tick.price <= bid1:
            direction = 2  # 主动卖
        
        print(f"价格: {tick.price}, 成交量: {tick.volume}, 成交额: {tick.turnover}, 方向: {direction}")
    """
    pass


# ========== 获取全部快照字段 ==========
def get_full_snapshot(tq, code):
    """获取完整快照数据"""
    snapshot = tq.get_market_snapshot(code)
    if not snapshot:
        return None
    
    return {
        "code": code,
        # 基础价格
        "last_price": snapshot.get("last_price", 0),
        "pre_close": snapshot.get("pre_close", 0),  # 昨收价
        "open": snapshot.get("open", 0),
        "high": snapshot.get("high", 0),
        "low": snapshot.get("low", 0),
        # 成交量成交额
        "volume": snapshot.get("volume", 0),
        "amount": snapshot.get("amount", 0),
        "avg_price": snapshot.get("avg_price", 0),
        # 涨跌停
        "up_limit": snapshot.get("up_limit", 0),
        "down_limit": snapshot.get("down_limit", 0),
        # 封单金额
        "up_volume": snapshot.get("up_volume", 0),
        "down_volume": snapshot.get("down_volume", 0),
        # 外盘内盘
        "outer_volume": snapshot.get("outer_volume", 0),
        "inner_volume": snapshot.get("inner_volume", 0),
        # 买盘 1-10
        "bid_price1": snapshot.get("bid_price1", 0),
        "bid_volume1": snapshot.get("bid_volume1", 0),
        "bid_price2": snapshot.get("bid_price2", 0),
        "bid_volume2": snapshot.get("bid_volume2", 0),
        "bid_price3": snapshot.get("bid_price3", 0),
        "bid_volume3": snapshot.get("bid_volume3", 0),
        "bid_price4": snapshot.get("bid_price4", 0),
        "bid_volume4": snapshot.get("bid_volume4", 0),
        "bid_price5": snapshot.get("bid_price5", 0),
        "bid_volume5": snapshot.get("bid_volume5", 0),
        "bid_price6": snapshot.get("bid_price6", 0),
        "bid_volume6": snapshot.get("bid_volume6", 0),
        "bid_price7": snapshot.get("bid_price7", 0),
        "bid_volume7": snapshot.get("bid_volume7", 0),
        "bid_price8": snapshot.get("bid_price8", 0),
        "bid_volume8": snapshot.get("bid_volume8", 0),
        "bid_price9": snapshot.get("bid_price9", 0),
        "bid_volume9": snapshot.get("bid_volume9", 0),
        "bid_price10": snapshot.get("bid_price10", 0),
        "bid_volume10": snapshot.get("bid_volume10", 0),
        # 卖盘 1-10
        "ask_price1": snapshot.get("ask_price1", 0),
        "ask_volume1": snapshot.get("ask_volume1", 0),
        "ask_price2": snapshot.get("ask_price2", 0),
        "ask_volume2": snapshot.get("ask_volume2", 0),
        "ask_price3": snapshot.get("ask_price3", 0),
        "ask_volume3": snapshot.get("ask_volume3", 0),
        "ask_price4": snapshot.get("ask_price4", 0),
        "ask_volume4": snapshot.get("ask_volume4", 0),
        "ask_price5": snapshot.get("ask_price5", 0),
        "ask_volume5": snapshot.get("ask_volume5", 0),
        "ask_price6": snapshot.get("ask_price6", 0),
        "ask_volume6": snapshot.get("ask_volume6", 0),
        "ask_price7": snapshot.get("ask_price7", 0),
        "ask_volume7": snapshot.get("ask_volume7", 0),
        "ask_price8": snapshot.get("ask_price8", 0),
        "ask_volume8": snapshot.get("ask_volume8", 0),
        "ask_price9": snapshot.get("ask_price9", 0),
        "ask_volume9": snapshot.get("ask_volume9", 0),
        "ask_price10": snapshot.get("ask_price10", 0),
        "ask_volume10": snapshot.get("ask_volume10", 0),
    }


def get_active_trade_direction(tq, code):
    """获取主动买卖方向的逐笔数据"""
    ticks = tq.get_history_ticks(code, count=10)
    if not ticks:
        return []
    
    snapshot = tq.get_market_snapshot(code)
    if not snapshot:
        return []
    
    ask1 = snapshot.get("ask_price1", 0)
    bid1 = snapshot.get("bid_price1", 0)
    
    result = []
    for tick in ticks:
        direction = 0
        if ask1 > 0 and tick.price >= ask1:
            direction = 1
        elif bid1 > 0 and tick.price <= bid1:
            direction = 2
        
        result.append({
            "code": code,
            "price": tick.price,
            "volume": tick.volume,
            "turnover": tick.turnover,
            "direction": direction,
            "side": "买" if direction == 1 else "卖" if direction == 2 else "中性"
        })
    
    return result


if __name__ == "__main__":
    print("L2数据模块使用说明:")
    print("=" * 50)
    print("1. TDXDataHelper - 数据处理类")
    print("2. L2DataPoller - 轮询器类")  
    print("3. get_full_snapshot() - 获取完整快照")
    print("4. get_active_trade_direction() - 获取带方向的逐笔")
    print("5. get_all_data() - 获取所有数据(快照+逐笔)")
    print("=" * 50)
    print("\n快速使用:")
    print("""
# 初始化
from tqcenter import tq
tq.initialize(__file__)

# 获取所有数据
data = get_all_data(tq, "000001.SZ")
# data包含: snapshot(快照), ticks(逐笔), active_ticks(带方向逐笔)

# 单独获取快照
snapshot = get_full_snapshot(tq, "000001.SZ")

# 单独获取逐笔
ticks = get_active_trade_direction(tq, "000001.SZ")
""")

def get_all_data(tq, code):
    """获取所有数据: 快照 + 逐笔 + 带方向的逐笔"""
    result = {
        "code": code,
        "snapshot": None,
        "ticks": [],
        "active_ticks": []
    }
    
    snapshot = tq.get_market_snapshot(code)
    if snapshot:
        result["snapshot"] = get_full_snapshot(tq, code)
    
    ticks = tq.get_history_ticks(code, count=10)
    if ticks:
        result["ticks"] = [
            {
                "price": tick.price,
                "volume": tick.volume,
                "turnover": tick.turnover,
                "time": str(tick.time)
            }
            for tick in ticks
        ]
        result["active_ticks"] = get_active_trade_direction(tq, code)
    
    return result
