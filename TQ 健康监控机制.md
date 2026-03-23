# TQ 健康监控机制 - 完整实现

##  核心逻辑

按照你的要求实现的 TQ 健康监控机制：

> "TQ 持续从客户端缓存拉取数据，你通过每 0.1 秒轮询数据，只要每次轮询的数据是变化的，说明 TQ 在正常工作。如果轮询到的数据不变了，你才去检查 TQ 是否在正常工作。"

## 🔄 工作流程（方案 2：全局监控）

```
开始监控
   ↓
每 0.1 秒轮询所有股票
   ├─ 轮询股票 A → 记录数据指纹
   ├─ 轮询股票 B → 记录数据指纹
   ├─ 轮询股票 C → 记录数据指纹
   └─ ... 轮询所有股票
   ↓
每 5 秒检查一次（只在第一次循环时检查）
   ↓
遍历所有已监控的股票
   ↓
发现有任何股票数据变化？
   ├─ 是 → TQ 正常 ✅
   │       - 重置失败计数 = 0
   │       - 重置检查时间 = 现在
   │       - 继续下一轮轮询
   │
   └─ 否（所有股票都不变）→ 失败计数 +1
            ↓
         失败 10 次？（50 秒）
            ├─ 是 → 尝试重连 TQ
            │      ├─ 成功 → 重置失败计数，重新加载配置 ✅
            │      └─ 失败 → 发送飞书警报，等待用户介入 🚨
            └─ 否 → 继续轮询
```

**核心思想**：
- ✅ 每 0.1 秒轮询**所有**股票
- ✅ 记录每只股票的数据指纹（价格 + 成交量）
- ✅ 每 5 秒检查一次：**只要有任何股票数据变化** → TQ 正常
- ✅ **所有股票数据都不变** → TQ 故障

## 🔧 关键参数

```python
# TQ 健康监控配置
TQ_CHECK_INTERVAL = 5      # 每 5 秒检查一次数据是否更新
TQ_MAX_FAILURES = 10       # 连续失败 10 次后触发重连
POLL_INTERVAL = 0.1        # 每 0.1 秒轮询一次数据
```

**时间计算**：
- 每次检查间隔：5 秒
- 连续失败 10 次 = 50 秒（约 1 分钟）
- 1 分钟后数据仍不更新 → 触发重连

## 📊 实现细节

### 1. 数据指纹记录（在轮询时）

```python
# 在主循环中，每轮询一只股票就记录一次
for code in TARGET_STOCKS:
    snapshot = tq.get_market_snapshot(code)
    
    # 记录数据指纹（价格 + 成交量）
    current_key = f"{code}_{snapshot.get('last_price', 0)}_{snapshot.get('volume', 0)}"
    last_snapshot_data[code] = current_key
```

### 2. 全局 TQ 健康检查（每 5 秒一次）

```python
def check_tq_health_global():
    """全局 TQ 健康检查"""
    
    # 检查是否到了检查时间（每 5 秒一次）
    if now - tq_last_check_time < TQ_CHECK_INTERVAL:
        return True  # 还没到检查时间
    
    # 遍历所有已监控的股票
    any_data_changed = False
    for code, last_key in last_snapshot_data.items():
        # 重新获取当前数据
        snapshot = tq.get_market_snapshot(code)
        current_key = f"{code}_{snapshot.get('last_price', 0)}_{snapshot.get('volume', 0)}"
        
        if last_key != current_key:
            # 有数据变化，TQ 正常
            any_data_changed = True
            last_snapshot_data[code] = current_key
            break
    
    # 重置检查时间
    tq_last_check_time = now
    
    if any_data_changed:
        tq_consecutive_failures = 0  # 重置失败计数
        return True
    else:
        # 所有股票数据都不变
        tq_consecutive_failures += 1
        log(f"[TQ HEALTH] All stocks data not updating, failures: {tq_consecutive_failures}/{TQ_MAX_FAILURES}")
        
        if tq_consecutive_failures >= TQ_MAX_FAILURES:
            return False  # 需要重连
        
        return True
```

**核心逻辑**：
- 每 0.1 秒轮询所有股票 → 记录数据指纹
- 每 5 秒检查一次 → 遍历所有股票
- **只要有任何股票数据变化** → TQ 正常
- **所有股票数据都不变** → TQ 故障

### 2. 自动重连机制

```python
def reconnect_tq():
    """重新初始化 TQ"""
    
    # 1. 清理旧连接
    if 'tqcenter.tq' in sys.modules:
        del sys.modules['tqcenter.tq']
    if 'tqcenter' in sys.modules:
        del sys.modules['tqcenter']
    
    # 2. 重新初始化
    result = tq_module.initialize(tdx_plugin_path)
    
    if result:
        # 成功：重置失败计数，清空旧数据
        tq_consecutive_failures = 0
        last_snapshot_data.clear()
        return True
    else:
        return False
```

### 3. 用户警报机制

```python
def send_tq_alert(msg):
    """发送 TQ 故障预警到飞书"""
    
    alert_msg = f"🚨 TQ 数据异常预警\n时间：{time.strftime('%Y-%m-%d %H:%M:%S')}\n详情：{msg}"
    send_feishu(alert_msg)
```

##  监控场景

### 场景 1：TQ 正常工作
```
09:30:00 - 轮询股票 A，价格=10.00，成交量=1000
09:30:01 - 轮询股票 A，价格=10.01，成交量=1100 ✅ 数据变化
09:30:02 - 轮询股票 A，价格=10.02，成交量=1200 ✅ 数据变化
... 继续正常监控
```

### 场景 2：TQ 短暂卡顿
```
09:30:00 - 轮询股票 A，价格=10.00，成交量=1000
09:30:01 - 轮询股票 A，价格=10.00，成交量=1000 ⚠️ 数据未变
09:30:02 - 轮询股票 A，价格=10.00，成交量=1000 ⚠️ 数据未变
... (等待 5 秒)
09:30:07 - 轮询股票 A，价格=10.01，成交量=1100 ✅ 数据恢复
→ 失败计数重置，继续监控
```

### 场景 3：TQ 故障（自动重连成功）
```
09:30:00 - 轮询股票 A，价格=10.00，成交量=1000
09:30:05 - 数据未变，失败计数=1
09:30:10 - 数据未变，失败计数=2
...
09:30:45 - 数据未变，失败计数=10 ⚠️ 触发重连
→ 执行 reconnect_tq()
→ 重连成功
→ 重新加载配置
→ 继续监控
```

### 场景 4：TQ 故障（重连失败，用户介入）
```
09:30:00 - 轮询股票 A，价格=10.00，成交量=1000
... (数据持续不变)
09:30:45 - 失败计数=10，触发重连
→ 执行 reconnect_tq()
→ 重连失败 ❌
→ 发送飞书警报：🚨 TQ 数据异常预警
→ 等待 60 秒
→ 用户介入：重启通达信/检查网络
```

## 📈 优势对比

| 特性 | 旧逻辑 | 新逻辑 |
|------|--------|--------|
| **监控方式** | 定时检查 TQ 连接 | 检查数据是否变化 |
| **重连频率** | 每 5 秒尝试重连 | 只在数据不变 50 秒后重连 |
| **日志噪音** | 大量重连失败日志 | 只在异常时记录 |
| **自愈能力** | 无 | 自动重连 + 自动重载配置 |
| **用户感知** | 频繁告警 | 只在需要时告警 |

## 🔍 日志示例

### 正常监控
```
[DEBUG] Processed 000001.SZ: Vol=123456
[DEBUG] Processed 000002.SZ: Vol=789012
```

### 数据异常（首次检测）
```
[TQ HEALTH] Data not updating for 000001.SZ, failures: 1/10
[TQ HEALTH] Data not updating for 000001.SZ, failures: 2/10
...
```

### 触发重连
```
[TQ HEALTH] Too many failures, attempting to reconnect...
[TQ RECONNECT] Clearing old TQ connection...
[TQ RECONNECT] Initializing new TQ connection...
[TQ RECONNECT] SUCCESS - TQ re-initialized
[TQ HEALTH] Reconnected successfully, reloading config...
Config reloaded: 150 stocks total
```

### 重连失败（需要用户介入）
```
[TQ RECONNECT] FAILED - initialize returned False
[TQ ALERT] TQ 重连失败，请检查网络或重启通达信客户端
[TQ HEALTH] Reconnect failed, waiting for user intervention
```

## 🚀 配置建议

### 调整检查频率
```python
# 更敏感（更快发现问题）
TQ_CHECK_INTERVAL = 3   # 每 3 秒检查一次
TQ_MAX_FAILURES = 5     # 15 秒后触发重连

# 更宽松（减少误报）
TQ_CHECK_INTERVAL = 10  # 每 10 秒检查一次
TQ_MAX_FAILURES = 15    # 150 秒后触发重连
```

### 关闭自动重连（只告警）
```python
TQ_MAX_FAILURES = 999999  # 几乎不会触发重连
```

### 关闭 TQ 监控（完全信任 TQ）
```python
# 注释掉 check_tq_health() 调用
# if not tq_health_checked:
#     ...
```

## 📝 总结

**核心思想**：
- ✅ 通过数据变化判断 TQ 健康状态
- ✅ 不频繁重连，只在必要时介入
- ✅ 自动重连 + 自动恢复
- ✅ 重连失败后及时告警
- ✅ 用户友好：只在需要时打扰用户

**预期效果**：
- 正常情况下：无感知，安静运行
- 短暂故障：自动恢复，无需人工介入
- 严重故障：及时告警，快速定位问题

这样的监控机制既保证了实时性，又减少了对用户的打扰！
