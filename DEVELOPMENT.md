# 开发文档

## 项目概述

**项目名称**: L2 DLL 通达信数据服务器重构  
**创建日期**: 2026-03-23  
**最后更新**: 2026-03-23  
**目标**: 将单一监控程序改造为服务器+消费业务的架构，解决tqcenter崩溃问题

---

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────┐
│                  TDXDataServer                       │
│  ┌─────────────┐    ┌──────────────────────────┐   │
│  │ 连接池(3个)  │───▶│ 分批拉取快照 (50股/批)    │   │
│  └─────────────┘    └──────────────────────────┘   │
│                              │                       │
│                              ▼                       │
│                    ┌──────────────────┐             │
│                    │ 成交量变化检测    │             │
│                    └──────────────────┘             │
│                              │                       │
│                              ▼                       │
│                    ┌──────────────────┐             │
│                    │ 大单预警 → 文件存储│             │
│                    └──────────────────┘             │
└─────────────────────────────────────────────────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │  文件共享存储      │
                    │  data/shared/     │
                    │  - alerts.json    │
                    │  - snapshots.json │
                    │  - status.json    │
                    └──────────────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │   消费业务程序    │
                    │   (独立进程)      │
                    └──────────────────┘
```

### 关键变更 (v1.2)

| 版本 | 共享机制 | 进程关系 | 说明 |
|------|----------|----------|------|
| v1.0 | multiprocessing.Manager | 必须父子进程 | 无法支持独立消费者 |
| v1.2 | 文件共享存储 | 任意独立进程 | ✅ 当前方案 |

---

## 功能模块

### 1. 连接池模块 (tq_connection_pool.py)

**状态**: ✅ 已完成  
**创建日期**: 2026-03-23

**功能点**:
- 单例模式管理TQ连接
- 最大连接数限制 (默认3个)
- 连接获取/释放机制
- 连接预热

**技术细节**:
- 使用 `threading.Lock` 保证线程安全
- 使用 `threading.RLock` 保护连接池操作
- 连接创建时重置 `tq._initialized = False` 和 `tq.run_id = -1`

**关键代码**:
```python
class TQConnectionPool:
    _instance = None
    _lock = threading.Lock()
    
    def get_connection(self, timeout=5.0):
        # 获取连接，超时返回None
        
    def release_connection(self, conn):
        # 释放连接回池
```

---

### 2. 文件共享存储 (shared_storage.py)

**状态**: ✅ 已完成  
**创建日期**: 2026-03-23  
**最后更新**: 2026-03-23

**功能点**:
- AlertSignal 数据结构定义
- SnapshotData 数据结构定义
- 文件读写操作
- 文件锁机制

**数据结构**:

```python
@dataclass
class AlertSignal:
    code: str           # 股票代码
    alert_type: str     # 预警类型: BIG_BUY / BIG_SELL
    price: float        # 成交价格
    volume: int         # 成交量
    amount: float       # 成交金额
    timestamp: float    # 时间戳
    stock_name: str     # 股票名称
    direction: int      # 方向: 1=买, 2=卖
```

**共享文件位置**:
```
data/shared/
├── alerts.json     # 预警信号列表
├── snapshots.json  # 快照数据
├── status.json     # 服务器状态
└── .lock           # 文件锁
```

**API**:
```python
storage = get_shared_storage()

# 预警信号
storage.add_alert(alert: AlertSignal) -> bool
storage.get_alerts() -> List[Dict]
storage.get_new_alerts(last_index: int) -> List[Dict]

# 快照数据
storage.update_snapshot(code: str, snapshot: SnapshotData) -> bool
storage.get_snapshots() -> Dict[str, Dict]

# 服务器状态
storage.update_status(status: Dict) -> bool
storage.get_status() -> Dict
```

---

### 3. 数据服务器 (tdx_data_server.py)

**状态**: ✅ 已完成  
**创建日期**: 2026-03-23  
**最后更新**: 2026-03-23

**功能点**:
- 配置加载 (JSON + TXT)
- 股票池管理 (自选股、板块、持仓)
- 分批快照拉取
- 成交量变化检测
- 逐笔数据获取
- 大单预警生成

**技术细节**:
- 使用 `SharedStorage` 作为共享存储
- 批次大小默认50，可配置
- 轮询间隔默认0.1秒
- 交易时段检测 (9:15-15:05)

**核心流程**:
1. 加载配置和股票池
2. 分批获取快照 (每批50股)
3. 检测成交量变化
4. 变化时获取逐笔数据
5. 判断大单并生成预警
6. 写入文件共享存储

---

### 4. 启动脚本 (run_server.py)

**状态**: ✅ 已完成  
**创建日期**: 2026-03-23

**功能点**:
- 命令行参数解析
- 服务器独立模式
- 服务器+消费者模式
- 优雅关闭

**使用方法**:
```bash
# 仅启动服务器
python run_server.py

# 启动服务器+消费者
python run_server.py --mode all

# 自定义参数
python run_server.py --connections 5 --batch-size 100
```

---

### 5. 测试数据生成器 (test_data_generator.py)

**状态**: ✅ 已完成  
**创建日期**: 2026-03-23

**功能点**:
- 生成模拟预警信号
- 生成模拟快照数据
- 用于非交易时段测试

**使用方法**:
```bash
python test_data_generator.py
```

---

## 配置文件

### ddyj_config.txt

位置: `D:\new_tdx64\PYPlugins\user\ddyj_config.txt`

格式:
```
策略自选
持仓
电力
新能源
```

### ddyj_monitor.json

位置: `c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\ddyj_monitor.json`

```json
{
    "buy_threshold": {"amount": 5000000, "volume": 10000},
    "sell_threshold": {"amount": 5000000, "volume": 10000},
    "cooldown_minutes": 1
}
```

---

## 依赖模块

| 模块 | 说明 |
|------|------|
| tqcenter | 通达信L2行情接口 |
| tdx_data_helper | 数据处理辅助类 |
| requests | HTTP请求 (飞书推送) |

---

## 变更历史

| 日期 | 版本 | 变更内容 |
|------|------|----------|
| 2026-03-23 | v1.0 | 初始架构：连接池、共享协议、数据服务器、启动脚本 |
| 2026-03-23 | v1.1 | 添加消费业务接入指南、测试数据生成器 |
| 2026-03-23 | v1.2 | **关键变更**: 改用文件共享存储替代multiprocessing.Manager，支持独立进程访问 |

---

## 消费业务接入

详见: [CONSUMER_GUIDE.md](CONSUMER_GUIDE.md)

**快速示例**:
```python
from shared_storage import AlertSignal, get_shared_storage

storage = get_shared_storage()
alerts = storage.get_alerts()

for alert_data in alerts:
    signal = AlertSignal.from_dict(alert_data)
    print(f"[{signal.alert_type}] {signal.code} {signal.stock_name}")
```
