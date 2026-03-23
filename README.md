# L2 DLL 通达信数据服务器

## 项目概述

这是一个基于 Python 的通达信 L2 行情数据服务器，采用**服务器+消费者**架构，解决 tqcenter 崩溃问题。

核心特性：
- **连接池管理**: 限制 TQ 连接数，防止资源耗尽
- **分批拉取**: 串行分批获取快照，避免并发问题
- **文件共享存储**: 支持多消费者独立访问
- **大单预警**: 实时检测大单并推送

---

## 核心目录结构

```
L2 DLL/
├── tdx_data_server.py      → 数据服务器主程序
├── tq_connection_pool.py   → TQ连接池管理
├── shared_storage.py       → 文件共享存储
├── run_server.py           → 启动脚本
├── test_data_generator.py  → 测试数据生成器
├── tdx_data_helper.py      → 数据处理辅助类
├── ddyj_monitor_l2_full.py → 原始单一程序(参考)
│
├── config/
│   └── monitored_blocks.txt → 监控板块配置
│
├── data/
│   ├── ddyj_monitor.json   → 阈值配置
│   └── shared/             → 共享数据目录
│       ├── alerts.json     → 预警信号
│       ├── snapshots.json  → 快照数据
│       └── status.json     → 服务器状态
│
├── DEVELOPMENT.md          → 开发文档
├── ISSUES.md               → 问题记录
├── CONSUMER_GUIDE.md       → 消费业务接入指南
└── README.md               → 本文件
```

---

## 常用开发命令

```bash
# 启动服务器
python run_server.py

# 启动服务器+消费者
python run_server.py --mode all

# 自定义参数
python run_server.py --connections 5 --batch-size 100

# 生成测试数据
python test_data_generator.py

# 查看服务器日志
type tdx_data_server.log
```

---

## 架构说明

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
           ┌───────────────────┼───────────────────┐
           │                   │                   │
           ▼                   ▼                   ▼
    ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
    │ 消费者A     │     │ 消费者B     │     │ 消费者C     │
    │ 大单推送    │     │ 信号记录    │     │ 板块分析    │
    │ (飞书通知)  │     │ (数据库)    │     │ (资金流)    │
    └─────────────┘     └─────────────┘     └─────────────┘
```

### 多消费者架构优势

| 特性 | 说明 |
|------|------|
| **发布-订阅模式** | 服务器发布一次，多消费者独立订阅 |
| **无锁读取** | 文件读取是操作系统级别，不会互相阻塞 |
| **状态自维护** | 每个消费者独立维护处理进度 |
| **业务隔离** | 不同消费者可关注不同数据，互不影响 |
| **扩展性强** | 新增消费者无需修改服务器或其他消费者 |

### 消费者业务示例

| 消费者 | 功能 | 数据处理 |
|--------|------|----------|
| 消费者A | 大单推送 | 读取预警，判断冷却，发送飞书 |
| 消费者B | 信号记录 | 读取预警，存入数据库 |
| 消费者C | 板块分析 | 读取预警，更新板块资金流 |

---

## 核心模块说明

| 模块 | 说明 |
|------|------|
| TQConnectionPool | TQ连接池，单例模式，最大3个连接 |
| TDXDataServer | 数据服务器，分批拉取快照，检测大单 |
| SharedStorage | 文件共享存储，支持多消费者 |
| AlertSignal | 预警信号数据结构 |
| SnapshotData | 快照数据结构 |

---

## 配置文件

### 监控配置 (ddyj_config.txt)
位置: `D:\new_tdx64\PYPlugins\user\ddyj_config.txt`

```
策略自选
持仓
电力
新能源
```

### 阈值配置 (ddyj_monitor.json)
位置: `c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\ddyj_monitor.json`

```json
{
    "buy_threshold": {"amount": 5000000, "volume": 10000},
    "sell_threshold": {"amount": 5000000, "volume": 10000},
    "cooldown_minutes": 1
}
```

---

## 消费业务接入

消费业务程序通过**文件共享存储**获取数据：

```python
import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_storage import AlertSignal, get_shared_storage

storage = get_shared_storage()
alerts = storage.get_alerts()

for alert_data in alerts:
    signal = AlertSignal.from_dict(alert_data)
    print(f"[{signal.alert_type}] {signal.code} {signal.stock_name}")
```

**共享文件位置**: `data/shared/`
- `alerts.json` - 预警信号列表
- `snapshots.json` - 快照数据
- `status.json` - 服务器状态

详细文档: [CONSUMER_GUIDE.md](CONSUMER_GUIDE.md)

---

## 一致性约定

### 服务器职责
- **只写不删**: 写入预警和快照数据，不主动删除
- **定期清理**: 清理过期数据（如1小时前的记录）
- **数据格式稳定**: 保持JSON结构兼容性

### 消费者职责
- **只读不删**: 读取数据，不删除文件
- **状态自维护**: 独立记录处理进度（如 `consumer_state.json`）
- **异常恢复**: 重启后能从上次进度继续处理

### 数据格式约定
```json
{
    "code": "000001.SZ",
    "alert_type": "BIG BUY",
    "price": 12.50,
    "volume": 500000,
    "amount": 6250000,
    "timestamp": 1742736001.123,
    "stock_name": "平安银行",
    "direction": 1
}
```

---

## 文档索引

| 文档 | 说明 |
|------|------|
| [DEVELOPMENT.md](DEVELOPMENT.md) | 开发文档 - 功能点、技术细节 |
| [ISSUES.md](ISSUES.md) | 问题记录 - 关键问题和下一步 |
| [CONSUMER_GUIDE.md](CONSUMER_GUIDE.md) | 消费业务接入指南 |

---

## 依赖环境

- Python 3.8+
- tqcenter (通达信 L2 行情接口)
- requests (飞书推送)

---

## 交易时段

- 上午: 9:15 - 11:30
- 下午: 13:00 - 15:05

非交易时段 TQ 无法初始化，服务器会等待交易时段自动重连。

---

## 故障排查

| 问题 | 解决方案 |
|------|----------|
| TQ初始化失败 | 非交易时段正常现象，等待交易时段 |
| alerts 为空 | 检查大单阈值配置或使用测试数据 |
| 服务器崩溃 | 查看日志: `tdx_data_server.log` |
| 消费者读取失败 | 确认服务器已启动，检查共享文件是否存在 |

---

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v1.2 | 2026-03-23 | 改用文件共享存储，支持多消费者独立访问 |
| v1.1 | 2026-03-23 | 添加消费业务接入指南、测试数据生成器 |
| v1.0 | 2026-03-23 | 初始架构：连接池、共享协议、数据服务器 |
