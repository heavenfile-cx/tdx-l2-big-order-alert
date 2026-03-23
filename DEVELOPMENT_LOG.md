# 大单预警系统 - 开发记录

## 项目概述
- **目标**：开发一个大单预警系统，监控指定板块的股票，当成交额超过阈值时触发预警
- **数据源**：服务器 ConsumerAPI（禁止直接从通达信本地缓存读取）
- **预警通知**：飞书通知 + 通达信TQ策略信号列表

---

## 已解决问题 ✅

### 问题1：板块解析返回0只股票

**症状**：监控股票为0，配置 `持仓 且 创新药` 解析失败

**排查过程**：
1. `BlockNameMapper.alias_to_block` 映射 `"持仓" → "CC"`
2. 调用 `ConsumerAPI.get_block_stocks("CC")` 返回空
3. 发现 `ConsumerAPI` 的 `get_block_stocks` 依赖 `self.block_loader`
4. 发现 `ddyj_single_file.py` 使用 `init_consumer_only()` 创建 ConsumerAPI

**根本原因**：
```python
# init_consumer_only() 的问题代码
def init_consumer_only(shm_name: str = "tdx_l2_shared_mem"):
    _consumer_api_instance = ConsumerAPI(shm_buffer)  # 没有传入 block_loader!
```

而 `ConsumerAPI.__init__`：
```python
def __init__(self, shm_buffer, block_loader=None):
    self.block_loader = block_loader  # 是 None

def get_block_stocks(self, block_name):
    if self.block_loader:  # None，所以返回空
        return self.block_loader.get_block_stocks(block_name)
    return []
```

**修复**：
```python
def init_consumer_only(shm_name: str = "tdx_l2_shared_mem"):
    block_loader = BlockLoader()
    block_loader.load()
    _consumer_api_instance = ConsumerAPI(shm_buffer, block_loader)
```

**避免方法**：
- **代码防护**：已在 `ConsumerAPI.get_block_stocks()` 中添加错误日志，当 `block_loader` 为 None 时会记录明确错误
- **关键原则**：`ConsumerAPI` 必须包含 `block_loader` 才能获取板块数据
- **验证方法**：检查 `ConsumerAPI.block_loader` 是否为 None
- **测试脚本**：
  ```python
  api = get_consumer_api()
  assert api.block_loader is not None, "ConsumerAPI 缺少 block_loader!"
  stocks = api.get_block_stocks("CC")
  assert len(stocks) > 0, "CC 板块数据为空!"
  ```

---

### 问题2：TQ框架无法在独立进程中初始化

**症状**：`local_tdx_tq_proxy.py` 运行时TQ初始化失败

**根本原因**：TQ框架 (`tqcenter`) 只能在通达信量化环境下运行，不能在普通Python进程中初始化

**解决方案**：改为写入CSV文件 + CSV监控策略
```
ddyj_single_file.py → 写入CSV → ddyj_csv_monitor.py → TQ信号列表
```

**避免方法**：TQ框架接口只能在通达信量化环境中使用

---

## 已完成功能

### 1. 板块表达式解析
- 支持 AND 逻辑（`持仓 且 创新药`）
- 优先使用 ConsumerAPI 获取板块数据
- 从配置文件 `config/monitored_blocks.txt` 读取板块表达式

### 2. 数据接收与处理
- `ConsumerDataSource` 通过 ConsumerAPI 接收实时数据
- `_subscribe_stocks` 存储监控股票列表
- 跨线程调用修复：使用 `_main_loop.call_soon_threadsafe()`

### 3. 大单预警判定
- 阈值：成交额 >= 500,000 元
- 冷却时间：300 秒（5分钟）

### 4. 飞书通知 ✅

### 5. 通达信TQ信号列表通知 ❌ 未解决
- **架构**：Python写入TQ标准CSV格式 → 通达信TQ策略读取CSV → 推送信号列表
- **问题**：`tq.send_signal()`方法不存在，所有尝试均失败
  - `send_signal`: 属性不存在
  - `send_warn`: 需要股票代码格式，但即使正确格式也失败
  - `send_message`: 调用成功，但消息不显示在信号列表中
  - `send_bt_data`: 未测试

### 6. CSV监控策略 ✅
- **文件**：`ddyj_csv_monitor.py`
- **功能**：通达信TQ策略，监控CSV文件
- **工作方式**：每3秒检查CSV，调用`send_message()`发送
- **问题**：TQ接口可以调用，但消息不显示在信号列表

---

## 架构说明

```
┌─────────────────────────────────────────────────────────────────┐
│                     ddyj_single_file.py                          │
│                    (大单预警主程序)                                │
├─────────────────────────────────────────────────────────────────┤
│ ConsumerDataSource                                               │
│   - get_block_stocks() → 调用 api.get_block_stocks()            │
│   - api = get_consumer_api()                                    │
│   - api.block_loader 必须不为 None!                              │
├─────────────────────────────────────────────────────────────────┤
│                     ↓                                            │
│           init_consumer_only()  ← 必须加载 BlockLoader!          │
│                     ↓                                            │
│              ConsumerAPI(shm_buffer, block_loader)               │
│                     ↓                                            │
│           BlockLoader.load() → 从 blk 文件加载板块数据            │
└─────────────────────────────────────────────────────────────────┘
```

**关键检查点**：
1. `ConsumerAPI.block_loader` 不能是 None
2. `BlockLoader.load()` 必须成功加载 CC.blk 等文件
3. `get_block_stocks("CC")` 必须返回非空列表

---

## 文件清单

| 文件 | 用途 |
|------|------|
| `ddyj_single_file.py` | 主程序（大单预警系统） |
| `ddyj_csv_monitor.py` | 通达信TQ策略CSV监控程序 |
| `tdx_unified_server_with_consumer.py` | 服务器程序 |
| `config/monitored_blocks.txt` | 监控板块配置 |
| `config/system_config.json` | 系统配置 |
| `config/feishu_webhook.txt` | 飞书Webhook地址 |
| `data/tq_signals/tq_signals.csv` | TQ信号CSV文件 |

## 监控板块配置
```
持仓 且 创新药
持仓 且 无人机
## 技术要点
- 所有数据必须从服务器 ConsumerAPI 获取
- `init_consumer_only` 必须加载 `BlockLoader`
- 跨线程调用需使用 `asyncio.get_running_loop().call_soon_threadsafe()`
- TQ框架 (`tqcenter`) 只能在通达信量化环境下使用

## 新增功能

### 7. 开盘忽略期 ✅
- **功能**：开盘后前3分钟（9:30-9:33）的预警数据被忽略
- **原因**：开盘瞬间波动太大，都是大单预警，容易刷屏
- **配置**：`AlertEngine.open_ignore_seconds = 180`
- **逻辑**：
  1. 检测到当前时间在9:30-9:33之间时，设置`open_ignore_start`
  2. 接下来的180秒内，所有预警被忽略
  3. 180秒后恢复正常预警，清除`open_ignore_start`

---

## 当前状态

| 功能 | 状态 | 说明 |
|------|------|------|
| 飞书通知 | ✅ | 正常工作 |
| CSV文件生成 | ✅ | 正常工作 |
| TQ信号列表 | ❌ | 接口可调用但不显示 |
| SharedStorage数据源 | ✅ | 2026-03-23 新增 |

## 架构重构 (2026-03-23) ✅

### 重构背景
服务器架构从共享内存改为文件共享 (multiprocessing.Manager + JSON文件)

### 新架构
```
服务器 → data/shared/snapshots.json & alerts.json ← 多个消费者
```

### 客户端适配
- 新增 `SharedStorageDataSource` 类替代 `ConsumerDataSource`
- 通过轮询 `data/shared/` 下的 JSON 文件获取数据
- 测试通过：能正常读取8只股票的快照数据

### 文档更新
- `CONSUMER_GUIDE.md` 添加了多消费者架构设计说明
- `DDYJ_CHANGES_REVERT.md` 记录了改动内容

---

## TQ接口调试总结

从`tqcenter.tq`对象的debug日志确认：
- `send_signal`: **不存在**
- `send_warn`: 存在，但需要股票代码格式，测试失败
- `send_message`: 存在，调用成功但消息不显示在信号列表
- `send_bt_data`: 存在，未充分测试

## 下一步

1. 继续研究TQ接口的正确用法
2. 或者接受当前状态，使用飞书通知作为主要通知方式
3. 考虑其他通知方案

```