# TQ 数据服务架构设计

## 🎯 架构优化建议

### 当前问题
- 多个程序同时尝试初始化 TQ
- 互相占用进程，导致 TQ 初始化失败
- 需要复杂的占用检测和重连逻辑

### 优化方案
**单一 TQ 数据服务 + 多个数据消费者**

```
┌─────────────────────────────────────────────────────┐
│              TQ Data Service (独立进程)              │
│  - 只由一个程序初始化 TQ                             │
│  - 持续接收实时数据                                  │
│  - 写入 Redis 缓存                                   │
│  - 健康监控和自动重连                                │
└─────────────────────────────────────────────────────┘
            ↓ 写入 Redis
            │
    ┌───────┴───────┬───────────┬───────────┐
    ↓               ↓           ↓           ↓
┌────────┐   ┌──────────┐  ┌─────────┐  ┌────────┐
│ DDYJ   │   │ DXMS     │  │ 其他    │  │ 其他   │
│ 大单监控│   │ 短线择时  │  │ 程序 1   │  │ 程序 2  │
│ (消费者)│   │ (消费者)  │  │ (消费者)│  │ (消费者)│
└────────┘   └──────────┘  └─────────┘  └─────────┘
    ↓               ↓           ↓           ↓
  读 Redis        读 Redis     读 Redis     读 Redis
  读不到报警      读不到报警    读不到报警    读不到报警
```

---

## 📋 实现方案

### 1. TQ Data Service（独立服务）

**职责**：
- ✅ 初始化 TQ（唯一）
- ✅ 持续接收实时数据
- ✅ 写入 Redis 缓存
- ✅ 健康监控
- ✅ 自动重连（失败时）
- ✅ 发送警报（重连失败）

**代码结构**：
```python
# tq_data_service.py
class TQDataService:
    def __init__(self):
        self.tq = None
        self.redis_client = RedisClient()
        
    def initialize_tq(self):
        """初始化 TQ（只执行一次）"""
        try:
            from tqcenter import tq
            result = tq.initialize(__file__)
            if result:
                self.tq = tq
                log("✅ TQ 初始化成功")
                return True
            else:
                log("❌ TQ 初始化失败")
                return False
        except Exception as e:
            log(f"❌ TQ 初始化异常：{e}")
            return False
    
    def run(self):
        """主循环"""
        # 初始化 TQ
        if not self.initialize_tq():
            send_alert("TQ 初始化失败，请检查")
            return
        
        # 持续接收数据
        while True:
            for stock in MONITOR_STOCKS:
                snapshot = self.tq.get_market_snapshot(stock)
                if snapshot:
                    # 写入 Redis
                    self.redis_client.set_stock_data(stock, snapshot)
            
            time.sleep(0.1)  # 100ms
```

### 2. 数据消费者（DDYJ/DXMS 等）

**职责**：
- ✅ 从 Redis 读取数据
- ✅ 处理数据逻辑（大单监控/短线择时）
- ✅ 读不到数据就报警
- ❌ **不初始化 TQ**
- ❌ **不尝试重连**

**代码结构**：
```python
# ddyj_monitor_l2_full.py
class DataConsumer:
    def __init__(self):
        self.redis_client = RedisClient()
        
    def get_stock_data(self, code):
        """从 Redis 获取股票数据"""
        data = self.redis_client.get_stock_data(code)
        
        if not data:
            # 读不到数据，报警
            send_alert(f"无法从 Redis 获取 {code} 数据")
            return None
        
        return data
    
    def run(self):
        """主循环"""
        while True:
            for stock in MONITOR_STOCKS:
                data = self.get_stock_data(stock)
                if data:
                    # 处理数据逻辑
                    self.process_data(stock, data)
            
            time.sleep(0.1)
```

---

## 🔧 Redis 数据结构

### 股票数据格式
```python
{
    "stock:000001.SZ": {
        "code": "000001.SZ",
        "price": 10.50,
        "volume": 123456,
        "amount": 1296789.00,
        "timestamp": 1710669000,
        "update_time": "2026-03-17 14:30:00"
    }
}
```

### 服务状态
```python
{
    "service:status": "running",
    "service:last_update": "2026-03-17 14:30:00",
    "service:tq_connected": True
}
```

---

## 📊 优势对比

### 当前架构 ❌

| 程序 | TQ 初始化 | 占用检测 | 重连逻辑 | 复杂度 |
|------|----------|---------|---------|--------|
| DDYJ | ✅ | ✅ | ✅ | 高 |
| DXMS | ✅ | ✅ | ✅ | 高 |
| 其他 | ✅ | ✅ | ✅ | 高 |

**问题**：
- 多个程序竞争 TQ
- 代码重复
- 日志噪音大
- 难以维护

### 优化架构 ✅

| 程序 | TQ 初始化 | 占用检测 | 重连逻辑 | 复杂度 |
|------|----------|---------|---------|--------|
| TQ Service | ✅ (唯一) | ❌ | ✅ | 中 |
| DDYJ | ❌ | ❌ | ❌ | 低 |
| DXMS | ❌ | ❌ | ❌ | 低 |
| 其他 | ❌ | ❌ | ❌ | 低 |

**优势**：
- ✅ 单一程序管理 TQ
- ✅ 无竞争，无占用
- ✅ 代码简洁
- ✅ 易于维护
- ✅ 职责清晰

---

## 🚀 实施步骤

### 第 1 步：创建 TQ Data Service

创建文件：`tq_data_service.py`

**核心功能**：
1. 初始化 TQ
2. 轮询所有监控股票
3. 写入 Redis
4. 健康监控
5. 失败重连

### 第 2 步：修改消费者程序

**DDYJ 修改**：
1. 移除 TQ 初始化代码
2. 移除占用检测代码
3. 添加 Redis 数据读取
4. 读不到数据就报警

**DXMS 修改**：
- 同上

### 第 3 步：测试验证

**测试场景**：
1. 启动 TQ Service
2. 启动 DDYJ
3. 启动 DXMS
4. 验证数据流
5. 验证报警

---

## 📝 日志示例

### TQ Service

```
[TQ Service] 正在初始化 TQ...
[TQ Service] ✅ TQ 初始化成功
[TQ Service] 开始轮询 37 只股票
[TQ Service] 数据已写入 Redis: 000001.SZ
[TQ Service] Redis 缓存更新：37/37 只股票
```

### DDYJ Consumer

```
[DDYJ 大单监控] 从 Redis 读取数据...
[DDYJ 大单监控] ✅ Redis 连接成功
[DDYJ 大单监控] 获取到 37 只股票数据
[DDYJ 大单监控] 开始监控大单...
[DDYJ 大单监控] [BIG BUY] 000001.SZ 价格=10.50 成交量=10000
```

### 异常情况

**TQ Service 故障**：
```
[TQ Service] ❌ TQ 连接断开
[TQ Service] 尝试重连...
[TQ Service] ❌ 重连失败
[TQ Service] 🚨 发送警报：TQ 服务故障
```

**DDYJ 读不到数据**：
```
[DDYJ 大单监控] ❌ 无法从 Redis 获取 000001.SZ 数据
[DDYJ 大单监控] 🚨 发送警报：TQ 服务可能故障
```

---

## 🎯 最佳实践

### TQ Service

```python
# 1. 只初始化一次
if not initialize_tq():
    send_alert("TQ 初始化失败")
    return

# 2. 持续写入 Redis
while True:
    for stock in stocks:
        data = tq.get_market_snapshot(stock)
        redis.set(f"stock:{stock}", data)
    time.sleep(0.1)

# 3. 故障自动重连
if tq_disconnected:
    if reconnect_tq():
        log("重连成功")
    else:
        send_alert("重连失败")
```

### Consumer

```python
# 1. 不初始化 TQ
# ❌ 不要这样做
# tq.initialize(__file__)

# 2. 只从 Redis 读取
data = redis.get(f"stock:{code}")

# 3. 读不到就报警
if not data:
    send_alert(f"无法获取 {code} 数据")
    continue

# 4. 处理数据
process_data(code, data)
```

---

## 📋 文件清单

### 新增文件
- `tq_data_service.py` - TQ 数据服务（新增）
- `redis_client.py` - Redis 客户端（已有）

### 修改文件
- `ddyj_monitor_l2_full.py` - 移除 TQ 初始化
- `dxms_tq_monitor.py` - 移除 TQ 初始化

### 配置文件
- `ddyj_config.txt` - 无需修改
- `redis_config.json` - Redis 配置（已有）

---

## 🎯 预期效果

### 资源占用

**改进前**：
- 3 个程序 × TQ 初始化 = 3 个 TQ 连接尝试
- 频繁冲突，资源浪费

**改进后**：
- 1 个 TQ Service × TQ 初始化 = 1 个 TQ 连接
- 无冲突，资源节约

### 代码复杂度

**改进前**：
- 每个程序 100+ 行 TQ 管理代码
- 3 个程序 = 300+ 行重复代码

**改进后**：
- TQ Service: 100 行
- 每个消费者：10 行 Redis 读取
- 总计：100 + 3×10 = 130 行
- **减少 170 行代码**

### 维护成本

**改进前**：
- TQ 问题需要检查 3 个程序
- 日志分散，难以定位

**改进后**：
- TQ 问题只检查 TQ Service
- 日志集中，快速定位

---

## 💡 总结

**核心思想**：
- ✅ 单一职责：TQ Service 专门管理 TQ
- ✅ 数据共享：Redis 作为数据中转
- ✅ 消费者简化：只读数据，不管理 TQ
- ✅ 解耦：TQ 故障不影响消费者逻辑

**立即收益**：
- ✅ 无 TQ 占用问题
- ✅ 代码更简洁
- ✅ 维护更容易
- ✅ 资源更节约

**是否需要我帮你实现这个架构？**
