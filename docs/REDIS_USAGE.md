# Redis数据采集服务使用说明

## 架构说明

```
                    ┌─────────────────┐
                    │   通达信客户端    │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  data_collector  │  (数据采集服务)
                    │   写入Redis      │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       ┌──────▼──────┐ ┌───▼────┐ ┌──────▼──────┐
       │  策略程序A   │ │策略程序B│ │  策略程序C   │
       │  (从Redis读) │ │        │ │  (从Redis读) │
       └─────────────┘ └────────┘ └─────────────┘
```

## 启动顺序

### 1. 启动Redis（只启动一次）
```bash
redis-server.exe
```

### 2. 启动数据采集服务
```bash
python data_collector.py
```
- 从通达信客户端采集数据
- 写入Redis
- 只需运行一个实例

### 3. 启动策略程序
策略程序会自动从Redis读取数据

## 快速接入示例

### 方法1：使用DataProvider（推荐）

```python
import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from data_provider_new import DataProvider

# 创建数据提供者，自动选择Redis或TQ
provider = DataProvider(use_redis=True)

# 获取行情快照
snapshot = provider.get_market_snapshot("000001.SZ")
print(f"最新价: {snapshot.get('Now')}")

# 获取逐笔数据
ticks = provider.get_history_ticks("000001.SZ", count=10)
for tick in ticks:
    print(f"时间: {tick['time']}, 价格: {tick['price']}")
```

### 方法2：直接使用RedisClient

```python
import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from redis_client import RedisClient, StockDataReader

# 连接Redis
redis = RedisClient()

# 获取监控的股票列表
stocks = redis.get_monitor_stocks()
print(f"监控股票: {stocks}")

# 读取股票行情
snapshot = redis.get_stock_snapshot("000001.SZ")
if snapshot:
    print(f"最新价: {snapshot.get('last_price')}")
    print(f"成交量: {snapshot.get('volume')}")

# 读取逐笔数据
ticks = redis.get_ticks("000001.SZ", count=10)
print(f"逐笔数据: {ticks}")

# 检查采集服务状态
status = redis.get_system_status()
print(f"采集服务状态: {status}")
```

## 数据结构

### 股票行情 (Hash)
```
Key: market:stock:{code}
Fields:
- last_price: 最新价
- open: 开盘价
- high: 最高价
- low: 最低价
- volume: 成交量
- amount: 成交额
- update_time: 更新时间戳
```

### 逐笔成交 (List)
```
Key: ticks:{code}
Value: JSON数组
[{"time": "14:30:25", "price": 10.5, "volume": 1000, "amount": 10500, "direction": 1}, ...]
```

### 监控股票列表 (Set)
```
Key: monitor:stocks
Value: ["000001.SZ", "600000.SH", ...]
```

### 系统状态 (String)
```
Key: system:status
Value: "running" | "stopped"
```

## 故障排除

### 1. Redis连接失败
```
Error: Redis连接失败
```
解决：确保Redis服务已启动 `redis-server.exe`

### 2. 数据为空
```
monitor:stocks = []
```
解决：检查配置文件 `ddyj_config.txt` 是否正确配置

### 3. 采集服务未运行
```
system:status = None
```
解决：启动数据采集服务 `python data_collector.py`

## 文件清单

| 文件 | 说明 |
|------|------|
| `redis_client.py` | Redis客户端 |
| `data_collector.py` | 数据采集服务 |
| `data_provider_new.py` | 数据提供者(支持Redis/TQ) |
