import redis
import json
import time
from typing import Optional, List, Dict, Any

class RedisClient:
    def __init__(self, host='localhost', port=6379, db=0, password=None):
        self.client = redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=True
        )
        self._test_connection()
    
    def _test_connection(self):
        try:
            self.client.ping()
        except redis.ConnectionError:
            raise Exception("Redis连接失败，请确保Redis服务已启动")
    
    def get_stock_snapshot(self, code: str) -> Optional[Dict]:
        key = f"market:stock:{code}"
        data = self.client.hgetall(key)
        if not data:
            return None
        return self._convert_numbers(data)
    
    def set_stock_snapshot(self, code: str, snapshot: Dict):
        key = f"market:stock:{code}"
        data = {k: v for k, v in snapshot.items() if v is not None}
        data['update_time'] = time.time()
        self.client.hset(key, mapping=data)
        self.client.expire(key, 3600)
    
    def get_ticks(self, code: str, count: int = 500) -> List[Dict]:
        key = f"ticks:{code}"
        ticks = self.client.lrange(key, 0, count - 1)
        return [json.loads(t) for t in ticks]
    
    def add_tick(self, code: str, tick: Dict):
        key = f"ticks:{code}"
        self.client.rpush(key, json.dumps(tick, ensure_ascii=False))
        self.client.ltrim(key, -500, -1)
        self.client.expire(key, 3600)
    
    def set_monitor_stocks(self, codes: List[str]):
        key = "monitor:stocks"
        if codes:
            self.client.delete(key)
            self.client.sadd(key, *codes)
        self.client.expire(key, 3600)
    
    def get_monitor_stocks(self) -> List[str]:
        key = "monitor:stocks"
        return list(self.client.smembers(key))
    
    def set_system_status(self, status: str):
        key = "system:status"
        self.client.set(key, status)
    
    def get_system_status(self) -> str:
        key = "system:status"
        return self.client.get(key) or "stopped"
    
    def set_last_update(self, timestamp: float = None):
        key = "system:last_update"
        self.client.set(key, timestamp or time.time())
    
    def get_last_update(self) -> float:
        key = "system:last_update"
        val = self.client.get(key)
        return float(val) if val else 0
    
    def _convert_numbers(self, data: Dict) -> Dict:
        result = {}
        for k, v in data.items():
            if k == 'update_time':
                result[k] = float(v)
            elif isinstance(v, str) and v.replace('.', '').replace('-', '').isdigit():
                result[k] = float(v)
            else:
                result[k] = v
        return result
    
    def health_check(self) -> bool:
        try:
            return self.client.ping()
        except:
            return False


class StockDataReader:
    def __init__(self, redis_client: RedisClient):
        self.redis = redis_client
    
    def get_market_snapshot(self, code: str) -> Optional[Dict]:
        return self.redis.get_stock_snapshot(code)
    
    def get_history_ticks(self, code: str, count: int = 10) -> List[Dict]:
        ticks = self.redis.get_ticks(code, count)
        return ticks[-count:] if len(ticks) > count else ticks
    
    def is_stock_tracked(self, code: str) -> bool:
        return self.redis.get_stock_snapshot(code) is not None
