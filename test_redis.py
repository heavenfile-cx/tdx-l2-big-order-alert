import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
from redis_client import RedisClient

r = RedisClient()
print(f"Ping: {r.health_check()}")
print(f"Keys: {r.client.keys('*')}")
print(f"Status: {r.get_system_status()}")
print(f"Monitor stocks: {r.get_monitor_stocks()}")
