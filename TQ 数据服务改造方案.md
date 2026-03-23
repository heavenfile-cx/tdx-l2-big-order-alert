# TQ 数据服务改造方案

## 当前状态

现有程序：`ddyj_monitor_l2_full.py`
- ✅ 已经包含完整的 TQ 初始化逻辑
- ✅ 已经有数据获取和处理逻辑
- ✅ 已经有 Redis 客户端集成
- ✅ 已经有交易时间判断
- ✅ 已经有 TQ 健康监控

## 问题

当前每个程序都尝试初始化 TQ，导致进程间竞争和冲突。

## 解决方案

### 方案 1：双模式运行（推荐）

**核心思路**：在现有程序中增加一个"服务模式"开关

```python
# 配置项
RUN_MODE = "service"  # "service" = TQ 服务模式，"consumer" = 消费者模式

if RUN_MODE == "service":
    # 初始化 TQ，轮询数据，写入 Redis
    initialize_tq()
    poll_and_write_redis()
else:
    # 只从 Redis 读取数据
    read_from_redis_only()
```

**优点**：
- 不需要创建新文件
- 所有代码已经存在
- 只需要添加一个配置开关
- 可以灵活切换角色

**实施步骤**：

1. 在配置文件添加 `RUN_MODE` 参数
2. 在主函数开始时判断模式
3. Service 模式：执行 TQ 初始化 + 数据轮询
4. Consumer 模式：跳过 TQ 初始化，直接从 Redis 读取

### 方案 2：完全分离（当前已做）

**文件结构**：
- `tq_data_service.py` - 专门的 TQ 服务程序
- `ddyj_consumer.py` - 消费者程序
- `ddyj_monitor_l2_full.py` - 保持原样（备用）

**优点**：
- 职责清晰
- 互不干扰

**缺点**：
- 需要维护多个文件
- 代码重复

## 推荐实施方案 1 的详细设计

### 1. 配置文件修改

在 `ddyj_config.txt` 中添加：

```
# 运行模式
# service = TQ 数据服务（初始化 TQ，写入 Redis）
# consumer = 消费者模式（只从 Redis 读取）
RUN_MODE=service
```

### 2. 代码修改

在 `ddyj_monitor_l2_full.py` 的 `main()` 函数开头：

```python
def main():
    global running, tq, tq_available
    
    log("=" * 60)
    log(f"{PROGRAM_NAME} {PROGRAM_VERSION} 启动")
    log(f"运行模式：{RUN_MODE}")
    log("=" * 60)
    
    if RUN_MODE == "service":
        # === TQ 服务模式 ===
        log("[SERVICE MODE] 初始化 TQ 数据服务...")
        
        # 1. 初始化 Redis
        redis_client = RedisClient()
        
        # 2. 判断交易时间
        if not is_trading_time():
            log("[SERVICE] 非交易时间，等待...")
            wait_until_trading_time()
        
        # 3. 初始化 TQ
        if not initialize_tq():
            send_alert("TQ 初始化失败")
            return
        
        # 4. 主循环：轮询股票 → 写入 Redis
        while running:
            poll_all_stocks_and_write_redis()
            time.sleep(POLL_INTERVAL)
    
    else:
        # === 消费者模式 ===
        log("[CONSUMER MODE] 从 Redis 读取数据...")
        
        # 1. 初始化 Redis（不初始化 TQ）
        redis_client = RedisClient()
        
        # 2. 主循环：从 Redis 读取 → 处理数据
        while running:
            for code in monitor_stocks:
                snapshot = redis_client.get_stock_snapshot(code)
                if snapshot:
                    process_stock_data(snapshot)
                else:
                    log(f"⚠️ 无法从 Redis 获取 {code} 数据")
            time.sleep(POLL_INTERVAL)
```

### 3. 函数拆分

需要创建的独立函数：

```python
def poll_all_stocks_and_write_redis():
    """轮询所有股票并写入 Redis（Service 模式专用）"""
    for code in MONITOR_STOCKS:
        snapshot = tq.get_market_snapshot(code)
        if snapshot:
            redis_client.set_stock_snapshot(code, snapshot)

def process_stock_from_redis(code):
    """从 Redis 获取并处理数据（Consumer 模式专用）"""
    snapshot = redis_client.get_stock_snapshot(code)
    if snapshot:
        # 原有的大单检测逻辑
        check_big_order(code, snapshot)
    else:
        log(f"⚠️ 无法获取 {code} 数据")
```

## 实施计划

### 阶段 1：代码重构（1-2 小时）

1. ✅ 提取 TQ 初始化代码到独立函数
2. ✅ 提取数据轮询代码到独立函数
3. ✅ 提取数据处理代码到独立函数
4. ✅ 添加 RUN_MODE 配置

### 阶段 2：测试验证（1 小时）

1. 启动 Service 模式程序
2. 验证 TQ 初始化成功
3. 验证 Redis 数据写入
4. 启动 Consumer 模式程序
5. 验证数据读取正常

### 阶段 3：部署（30 分钟）

1. 配置主程序为 Service 模式
2. 配置其他程序为 Consumer 模式
3. 验证所有程序正常运行

## 代码示例

### Service 模式主循环

```python
def run_as_service():
    """运行在 TQ 服务模式"""
    log("[SERVICE] 启动 TQ 数据服务...")
    
    # 初始化
    if not initialize_redis():
        return
    if not is_trading_time():
        wait_for_trading_time()
    if not initialize_tq():
        send_alert("TQ 初始化失败")
        return
    
    # 主循环
    while running:
        for code in monitor_stocks:
            try:
                # 从 TQ 获取数据
                snapshot = tq.get_market_snapshot(code)
                
                # 写入 Redis
                if snapshot:
                    redis_client.set_stock_snapshot(code, snapshot)
            except Exception as e:
                log(f"获取 {code} 数据失败：{e}")
        
        time.sleep(POLL_INTERVAL)
```

### Consumer 模式主循环

```python
def run_as_consumer():
    """运行在消费者模式"""
    log("[CONSUMER] 启动数据消费者...")
    
    # 只初始化 Redis
    if not initialize_redis():
        return
    
    # 主循环
    while running:
        data_ok = 0
        data_fail = 0
        
        for code in monitor_stocks:
            try:
                # 从 Redis 获取数据
                snapshot = redis_client.get_stock_snapshot(code)
                
                if snapshot:
                    # 处理数据（大单检测等）
                    process_stock_data(code, snapshot)
                    data_ok += 1
                else:
                    data_fail += 1
            except Exception as e:
                log(f"处理 {code} 异常：{e}")
                data_fail += 1
        
        # 定期报告
        if data_fail > 0 and data_ok == 0:
            log("🚨 所有股票数据获取失败，TQ 服务可能故障")
        
        time.sleep(POLL_INTERVAL)
```

## 配置文件示例

### Service 程序配置（ddyj_config.txt）

```
# 运行模式
RUN_MODE=service

# 监控股票
MONITOR_STOCKS=000001.SZ,000002.SZ,600000.SH

# 大单阈值
BUY_AMOUNT=500000
SELL_AMOUNT=500000
```

### Consumer 程序配置（ddyj_consumer_config.txt）

```
# 运行模式
RUN_MODE=consumer

# 监控股票（从 Redis 读取）
MONITOR_STOCKS=000001.SZ,000002.SZ,600000.SH

# 大单阈值
BUY_AMOUNT=500000
SELL_AMOUNT=500000
```

## 启动命令

### 启动 Service 程序

```bash
python ddyj_monitor_l2_full.py
# 或
run_tq_service.bat
```

### 启动 Consumer 程序

```bash
python ddyj_monitor_l2_full.py consumer
# 或
run_consumer.bat
```

## 日志示例

### Service 模式日志

```
[09:15:00] ============================================================
[09:15:00] DDYJ 大单监控 v2.0 启动
[09:15:00] 运行模式：service
[09:15:00] ============================================================
[09:15:00] [SERVICE] 初始化 Redis...
[09:15:00] ✅ Redis 连接成功
[09:15:00] [SERVICE] 判断交易时间...
[09:15:00] ✅ 当前是交易时间
[09:15:00] [SERVICE] 初始化 TQ...
[09:15:01] ✅ TQ 初始化成功
[09:15:01] [SERVICE] 开始轮询 50 只股票...
[09:15:31] ✅ 正常运行 - 已轮询 300 次
```

### Consumer 模式日志

```
[09:15:00] ============================================================
[09:15:00] DDYJ 大单监控 v2.0 启动
[09:15:00] 运行模式：consumer
[09:15:00] ============================================================
[09:15:00] [CONSUMER] 初始化 Redis...
[09:15:00] ✅ Redis 连接成功
[09:15:00] [CONSUMER] 开始从 Redis 读取数据...
[09:15:31] ✅ 正常 - 成功：50, 失败：0
[09:16:01] 🚨 BIG BUY: 000001 价格=10.50 成交量=5000 金额=52500
```

## 总结

**推荐方案 1**，因为：
1. ✅ 代码已经存在，只需重构
2. ✅ 一个文件两种模式，维护简单
3. ✅ 灵活配置，随时切换
4. ✅ 不需要学习新架构

**实施时间**：2-3 小时
**风险**：低（原有功能保持不变）
**收益**：彻底解决 TQ 占用问题
