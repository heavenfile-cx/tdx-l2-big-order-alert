# 通达信数据服务化技术需求方案（进程内调用版）

## 1. 背景与目标

### 1.1 当前问题

- **重复初始化**: 每个策略独立调用 `tq.initialize()`，导致 TQ 连接冲突
- **资源浪费**: 多个策略同时连接通达信，重复获取相同数据
- **维护困难**: 策略代码耦合 TQ 调用，难以复用
- **性能瓶颈**: 每个策略都直接访问通达信接口，响应慢

### 1.2 目标

将通达信数据缓存模块化，构建"采集-缓存-消费"架构：
- **数据采集**: 负责连接通达信，定时采集行情数据到缓存
- **数据缓存**: 内存中维护最新行情数据（快照+逐笔）
- **业务策略**: 查询缓存数据 + 自定义数据分析 + 业务判断

### 1.3 方案选择

**进程内模块调用** - 延迟最低，实现最简单，不易出问题

```
┌─────────────────────────────────────────────────────────────────┐
│                        通达信客户端                               │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                     DataCollector (采集层)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │ TQ连接管理器   │  │ 数据缓存层   │  │ 定时采集任务         │ │
│  │               │  │              │  │                      │ │
│  │ - 自动重连    │  │ - 股票快照   │  │ - 每0.1秒更新缓存    │ │
│  │ - 异常恢复    │  │ - 逐笔数据   │  │                      │ │
│  └──────────────┘  └──────────────┘  └──────────────────────┘ │
└─────────────────────────┬───────────────────────────────────────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
         ▼                ▼                ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  策略A (消费)   │ │  策略B (消费)   │ │  策略C (消费)   │
│                 │ │                 │ │                 │
│  query_cache() │ │  query_cache()  │ │  query_cache()  │
│       ↓        │ │       ↓        │ │       ↓        │
│  get_active_   │ │  自定义分析     │ │  自定义分析     │
│    ticks()     │ │                 │ │                 │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

## 2. 层级职责

### 2.1 服务层（数据转发）

| 功能 | 说明 |
|------|------|
| TQ连接管理 | 连接通达信、自动重连 |
| 快照采集 | 定时获取所有监控股票的快照 |
| 逐笔采集 | 定时获取逐笔数据 |
| 缓存管理 | 存储快照和逐笔数据 |
| 查询接口 | 提供数据查询API |

### 2.2 策略层（业务逻辑）

| 功能 | 说明 |
|------|------|
| 数据分析 | 逐笔分析（get_active_ticks）、自定义计算 |
| 业务判断 | 买入/卖出条件判断 |
| 预警通知 | 飞书/微信/短信通知 |
| 冷却机制 | 避免重复预警 |

## 3. 模块设计

### 3.1 目录结构

```
tdx_data_service/
├── __init__.py           # 导出TDXDataService
├── config.py              # 配置管理
├── tq_manager.py         # TQ连接管理
├── cache.py              # 数据缓存
├── collector.py          # 数据采集器
├── api.py               # 对外查询接口
└── example/
    ├── __init__.py
    ├── strategy.py      # 策略示例（含get_active_ticks）
    └── main.py          # 启动入口
```

### 3.2 服务层接口

```python
# tdx_data_service/api.py

class TDXDataService:
    """通达信数据服务 - 进程内调用"""
    
    # ========== 数据查询接口 ==========
    
    def get_market_snapshot(self, code: str) -> Optional[dict]:
        """获取单只股票快照"""
        return self.cache.snapshots.get(code)
    
    def get_market_snapshot_batch(self, codes: List[str]) -> Dict[str, dict]:
        """批量获取股票快照"""
        return {code: self.cache.snapshots.get(code) for code in codes}
    
    def get_history_ticks(self, code: str, count: int = 10) -> List[dict]:
        """获取逐笔数据"""
        ticks = self.cache.ticks.get(code, [])
        return ticks[-count:] if ticks else []
    
    def get_stock_list_in_sector(self, sector: str) -> List[str]:
        """获取板块股票列表"""
        return list(self.cache.sector_stocks.get(sector, []))
    
    def get_positions(self) -> Dict[str, dict]:
        """获取持仓数据"""
        return self.cache.positions.copy()
    
    # ========== 服务控制接口 ==========
    
    def start(self, watch_codes: List[str], interval: float = 0.1):
        """启动数据采集"""
        pass
    
    def stop(self):
        """停止数据采集"""
        pass

# 全局单例
_data_service = None

def get_data_service() -> TDXDataService:
    """获取数据服务单例"""
    global _data_service
    if _data_service is None:
        _data_service = TDXDataService()
    return _data_service
```

### 3.3 策略层示例（保留原有逻辑）

```python
# strategy.py

from tdx_data_service import get_data_service

# 获取数据服务
ds = get_data_service()

def get_active_ticks(code: str):
    """从缓存数据还原主动买卖方向（与原full版相同逻辑）"""
    ticks = ds.get_history_ticks(code, count=10)
    snapshot = ds.get_market_snapshot(code)
    
    if not ticks or not snapshot:
        return []
    
    ask1 = snapshot.get("ask_price1", 0)
    bid1 = snapshot.get("bid_price1", 0)
    
    active_ticks = []
    for tick in ticks:
        direction = 0
        if ask1 > 0 and tick.price >= ask1:
            direction = 1  # 主动买
        elif bid1 > 0 and tick.price <= bid1:
            direction = 2  # 主动卖
        
        if direction > 0:
            active_ticks.append({
                "tick": tick,
                "direction": direction
            })
    
    return active_ticks

def check_big_trade(code: str, buy_threshold: int = 5000000):
    """检查大单交易"""
    snapshot = ds.get_market_snapshot(code)
    if not snapshot:
        return
    
    current_vol = snapshot.get("volume", 0)
    
    # 检查逐笔数据
    active_ticks = get_active_ticks(code)
    
    for tick_data in active_ticks:
        tick = tick_data["tick"]
        direction = tick_data["direction"]
        amount = tick.get("turnover", 0)
        
        if direction == 1 and amount >= buy_threshold:
            print(f"BIG BUY: {code} {tick.get('price')} {amount}")

def run_strategy():
    """运行策略"""
    watch_codes = ["000001.SZ", "600000.SH"]
    ds.start(watch_codes=watch_codes, interval=0.1)
    
    while True:
        for code in watch_codes:
            check_big_trade(code)
        time.sleep(1)
```

## 4. 延迟分析

| 操作 | 延迟 | 说明 |
|------|------|------|
| 缓存读取 | ~0.001ms | dict直接访问 |
| 逐笔分析 | ~1ms | 本地计算 |
| TQ采集 | ~5-20ms | 进程间通信 |
| 轮询间隔 | 0.1秒 | 可配置 |

**策略端感知延迟**: 缓存读取+分析约1-2ms，完全满足实时性需求

## 5. 完整文件清单

| 文件 | 职责 | 归属 |
|------|------|------|
| `__init__.py` | 导出TDXDataService | 服务层 |
| `config.py` | 配置 | 服务层 |
| `tq_manager.py` | TQ连接管理 | 服务层 |
| `cache.py` | 数据缓存 | 服务层 |
| `collector.py` | 数据采集 | 服务层 |
| `api.py` | 查询接口 | 服务层 |
| `strategy.py` | 策略逻辑 | 策略层 |

## 6. 使用流程

```python
# main.py

from tdx_data_service import TDXDataService

# 1. 初始化服务
service = TDXDataService({
    "plugin_path": r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2.py"
})

# 2. 启动数据采集
service.start(
    watch_codes=["000001.SZ", "600000.SH"],
    interval=0.1
)

# 3. 策略业务逻辑
while True:
    # 查询缓存
    snapshot = service.get_market_snapshot("000001.SZ")
    
    # 自定义分析（与原full版get_active_ticks相同逻辑）
    ticks = service.get_history_ticks("000001.SZ", count=10)
    
    # 业务判断...
    
    time.sleep(1)

# 4. 停止服务
service.stop()
```

## 7. 注意事项

1. **单实例**: TQ只能初始化一次，整个进程共享一个TDXDataService
2. **线程安全**: 采集线程写入，策略线程读取，建议用copy()获取数据副本
3. **监控列表**: 先设置watch_codes再启动采集
4. **异常处理**: TQ断开时自动重连，策略端无需感知
5. **数据处理**: 逐笔分析等复杂逻辑保留在策略层，服务层只做数据转发
