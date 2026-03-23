# 通达信数据服务化技术需求方案

## 1. 背景与问题

### 1.1 当前问题

- **重复初始化**: 每个策略独立调用 `tq.initialize()`，导致 TQ 连接冲突
- **资源浪费**: 多个策略同时连接通达信，重复获取相同数据
- **维护困难**: 策略代码耦合 TQ 调用，难以复用
- **性能瓶颈**: 每个策略都直接访问通达信接口，响应慢

### 1.2 目标

将通达信数据缓存服务化，构建"生产者-消费者"架构：
- 通达信数据服务（Producer）: 负责连接通达信，缓存实时行情数据
- 业务策略（Consumer）: 通过接口查询缓存数据，不直接访问通达信

## 2. 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                        通达信客户端                               │
│                     (数据源提供者)                               │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TDX Data Service                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │ TQ连接管理器   │  │ 数据缓存层   │  │ 行情推送服务         │ │
│  │               │  │              │  │ (WebSocket/HTTP)    │ │
│  │ - 自动重连    │  │ - 股票快照   │  │                      │ │
│  │ - 异常恢复    │  │ - 逐笔数据   │  │ - 轮询模式          │ │
│  │ - 连接池      │  │ - 板块数据   │  │ - 订阅模式          │ │
│  └──────────────┘  └──────────────┘  └──────────────────────┘ │
└─────────────────────────┬───────────────────────────────────────┘
                          │
         ┌────────────────┼────────────────┐
         │                │                │
         ▼                ▼                ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  策略A (消费)   │ │  策略B (消费)   │ │  策略C (消费)   │
│  大单监控       │ │  涨跌幅监控     │ │  资金流向监控   │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

## 3. 技术方案

### 3.1 数据缓存设计

```python
# 内存缓存结构
class MarketDataCache:
    """股票行情缓存"""
    
    # 快照数据: {code: Snapshot}
    snapshots: Dict[str, Snapshot]
    
    # 逐笔数据: {code: List[Tick]}
    ticks: Dict[str, List[Tick]]
    
    # 板块股票列表: {sector_name: Set[code]}
    sector_stocks: Dict[str, Set[str]]
    
    # 持仓数据
    positions: Dict[str, Position]
```

### 3.2 服务接口设计

```python
class TDXDataService:
    """通达信数据服务"""
    
    def get_market_snapshot(code: str) -> Optional[Snapshot]:
        """获取股票快照"""
        return cache.snapshots.get(code)
    
    def get_market_snapshot_batch(codes: List[str]) -> Dict[str, Snapshot]:
        """批量获取股票快照"""
        return {code: cache.snapshots.get(code) for code in codes}
    
    def get_history_ticks(code: str, count: int = 10) -> List[Tick]:
        """获取逐笔数据"""
        return cache.ticks.get(code, [])[-count:]
    
    def get_stock_list_in_sector(sector: str) -> List[str]:
        """获取板块股票列表"""
        return list(cache.sector_stocks.get(sector, []))
    
    def get_positions() -> Dict[str, Position]:
        """获取持仓"""
        return cache.positions.copy()
    
    def subscribe(callback: Callable):
        """订阅数据变化推送"""
        pass
```

### 3.3 部署模式

#### 方案A: 独立进程模式（推荐）

```
tdx_data_service.py  (独立进程，端口8765)
       │
       ▼ HTTP/WebSocket
strategy.py         (消费端)
```

#### 方案B: 进程内模块模式

```
main.py
  │
  ├─ TDXDataService (服务模块)
  │
  ├─ StrategyA
  │
  └─ StrategyB
```

## 4. 实现细节

### 4.1 TQ连接管理

```python
class TQConnectionManager:
    """TQ连接管理器"""
    
    def __init__(self):
        self.tq = None
        self.connected = False
    
    def connect(self) -> bool:
        """建立连接"""
        from tqcenter import tq
        self.tq = tq
        self.tq.initialize(PLUGIN_PATH)
        self.connected = True
        return True
    
    def reconnect(self):
        """重连机制"""
        for attempt in range(MAX_RECONNECT_ATTEMPTS):
            try:
                if self.connect():
                    log("TQ reconnected")
                    return
            except Exception as e:
                log(f"Reconnect failed: {e}")
                time.sleep(RECONNECT_INTERVAL)
```

### 4.2 数据采集

```python
class DataCollector:
    """数据采集器"""
    
    def __init__(self, cache: MarketDataCache, tq_manager: TQConnectionManager):
        self.cache = cache
        self.tq = tq_manager.tq
        self.running = True
    
    def collect_snapshot(self, codes: List[str]):
        """采集快照数据"""
        for code in codes:
            try:
                snapshot = self.tq.get_market_snapshot(code)
                if snapshot:
                    self.cache.snapshots[code] = snapshot
            except Exception as e:
                log(f"Collect snapshot failed {code}: {e}")
    
    def collect_ticks(self, codes: List[str]):
        """采集逐笔数据"""
        for code in codes:
            try:
                ticks = self.tq.get_history_ticks(code, count=100)
                if ticks:
                    self.cache.ticks[code] = ticks
            except Exception as e:
                log(f"Collect ticks failed {code}: {e}")
```

### 4.3 消费端示例

```python
class StrategyConsumer:
    """策略消费者"""
    
    def __init__(self, service_url: str):
        self.base_url = service_url
    
    def get_snapshot(self, code: str) -> dict:
        """查询快照"""
        resp = requests.get(f"{self.base_url}/snapshot/{code}")
        return resp.json()
    
    def get_ticks(self, code: str, count: int = 10) -> list:
        """查询逐笔"""
        resp = requests.get(f"{self.base_url}/ticks/{code}?count={count}")
        return resp.json()
```

## 5. API 接口规范

### 5.1 HTTP API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /health | 健康检查 |
| GET | /snapshot/{code} | 获取单票快照 |
| POST | /snapshot/batch | 批量获取快照 |
| GET | /ticks/{code} | 获取逐笔数据 |
| GET | /sector/{name} | 获取板块股票 |
| GET | /positions | 获取持仓 |

### 5.2 WebSocket

| 事件 | 方向 | 说明 |
|------|------|------|
| subscribe | Client→Server | 订阅股票 |
| unsubscribe | Client→Server | 取消订阅 |
| snapshot_update | Server→Client | 快照推送 |
| tick_update | Server→Client | 逐笔推送 |

## 6. 部署配置

### 6.1 配置文件

```yaml
# tdx_data_service.yaml
service:
  host: "0.0.0.0"
  port: 8765
  workers: 4

tq:
  plugin_path: "D:\\new_tdx64\\PYPlugins\\user\\ddyj_monitor_l2.py"
  reconnect_interval: 30
  max_reconnect: 10

cache:
  snapshot_ttl: 60      # 快照缓存时间(秒)
  tick_history: 500     # 逐笔历史条数
  update_interval: 0.1  # 更新间隔(秒)

stocks:
  default_watchlist:    # 默认监控列表
    - "000001.SZ"
    - "600000.SH"
```

### 6.2 启动命令

```bash
# 启动服务
python tdx_data_service.py --config tdx_data_service.yaml

# 启动消费策略
python strategy_consumer.py --service-url http://localhost:8765
```

## 7. 监控与运维

### 7.1 健康检查

- TQ连接状态
- 缓存数据更新时间
- API响应时间
- WebSocket连接数

### 7.2 日志

- 数据采集统计
- API调用日志
- 异常记录

## 8. 优势总结

| 特性 | 改进前 | 改进后 |
|------|--------|--------|
| TQ初始化 | 每个策略独立初始化 | 服务统一初始化 |
| 数据获取 | 直接访问通达信 | 访问本地缓存 |
| 响应速度 | 慢，受网络影响 | 快，本地内存访问 |
| 资源占用 | 多连接重复获取 | 单连接复用数据 |
| 维护性 | 策略耦合TQ | 策略纯业务逻辑 |

## 9. 开发计划

1. **Phase 1**: 实现 TQ连接管理器 + 基础缓存
2. **Phase 2**: 实现 HTTP API 服务
3. **Phase 3**: 迁移现有策略为消费端
4. **Phase 4**: 添加 WebSocket 推送支持
5. **Phase 5**: 完善监控告警
