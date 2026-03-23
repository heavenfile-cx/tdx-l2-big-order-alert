# TQ 健康监控测试指南

## 测试场景

### 场景 1：TQ 被占用（当前状态）✅ 已验证

**状态**：另一个程序正在使用 TQ 连接

**预期行为**：
```
[12:15:19] 初始化错误：返回 ID 小于 0
[12:15:19] TQ init failed: TQ 数据接口初始化失败，using local data only
[12:15:19] Monitoring 37 stocks (polling 0.1s)
[12:15:19] TQ status: Not available
[12:15:19] Starting monitoring loop...
[12:15:49] [WARN] TQ not connected, running in local mode only
```

**实际结果**：✅ 符合预期
- TQ 初始化失败被正确捕获
- 程序进入本地模式
- 每 30 秒记录一次警告
- 不尝试重连（避免日志噪音）

---

### 场景 2：TQ 可用但数据不变化（非交易时间） 待测试

**操作步骤**：
1. 停止占用 TQ 的另一个程序
2. 重启程序：`python ddyj_monitor_l2_full.py`
3. 观察日志

**预期行为**：

**阶段 1：TQ 初始化成功**
```
[12:XX:XX] TQ initialize result: True
[12:XX:XX] TQ initialized successfully - will receive real-time data push
[12:XX:XX] Monitoring 37 stocks (polling 0.1s)
[12:XX:XX] TQ status: Available
[12:XX:XX] Starting monitoring loop...
```

**阶段 2：数据不变化检测（每 5 秒一次）**
```
[12:XX:05] [TQ HEALTH] All stocks data not updating, failures: 1/10
[12:XX:10] [TQ HEALTH] All stocks data not updating, failures: 2/10
[12:XX:15] [TQ HEALTH] All stocks data not updating, failures: 3/10
...
[12:XX:45] [TQ HEALTH] All stocks data not updating, failures: 10/10
```

**阶段 3：自动重连**
```
[12:XX:45] [TQ HEALTH] Too many failures, attempting to reconnect...
[12:XX:45] [TQ RECONNECT] Clearing old TQ connection...
[12:XX:45] [TQ RECONNECT] Initializing new TQ connection...
[12:XX:46] [TQ RECONNECT] SUCCESS - TQ re-initialized
[12:XX:46] [TQ HEALTH] Reconnected successfully, reloading config...
Config reloaded: 37 stocks total
```

**阶段 4：重连失败（如果 TQ 仍不可用）**
```
[12:XX:46] [TQ RECONNECT] FAILED - initialize returned False
[12:XX:46] [TQ ALERT] TQ 重连失败，请检查网络或重启通达信客户端
[12:XX:46] [TQ HEALTH] Reconnect failed, waiting for user intervention
```

**阶段 5：等待用户介入**
```
程序暂停 60 秒，等待用户处理
```

---

### 场景 3：TQ 正常工作（交易时间）📋 待测试

**操作步骤**：
1. 在交易时间（9:30-11:30 或 13:00-15:00）运行程序
2. 观察日志

**预期行为**：

**正常监控（数据持续变化）**
```
[09:30:00.0] [DEBUG] Processed 000001.SZ: Vol=123456
[09:30:00.1] [DEBUG] Processed 000002.SZ: Vol=789012
...
[09:30:05.0] [DEBUG] Data OK, checked: 37, valid: 35
```

**TQ 健康检查（每 5 秒一次，但数据在变化）**
```
[09:30:05.0] TQ 健康检查：发现数据变化 ✅
→ 重置失败计数 = 0
→ 重置检查时间 = 现在
→ 继续监控
```

**永远不会触发重连**（因为数据一直在变化）

---

## 测试检查清单

### ✅ 已验证
- [x] TQ 初始化失败检测
- [x] 本地模式运行
- [x] 系统板块解析（infoharbor_block.dat）
- [x] 自定义板块加载（blocknew/*.blk）
- [x] 中文"或"和"且"解析

### 📋 待测试（需要你手动）
- [ ] TQ 可用但数据不变化（非交易时间）
- [ ] 自动重连机制
- [ ] 重连失败警报
- [ ] 交易时间正常监控
- [ ] 数据变化时 TQ 健康检查

---

## 关键日志模式

### 正常监控
```
[DEBUG] Processed XXXXXX.SZ: Vol=XXXXX
[DEBUG] Data OK, checked: 37, valid: 35
```

### TQ 故障检测
```
[TQ HEALTH] All stocks data not updating, failures: X/10
```

### 自动重连
```
[TQ RECONNECT] Clearing old TQ connection...
[TQ RECONNECT] Initializing new TQ connection...
[TQ RECONNECT] SUCCESS - TQ re-initialized
```

### 重连失败（需要用户介入）
```
[TQ ALERT] TQ 重连失败，请检查网络或重启通达信客户端
[TQ HEALTH] Reconnect failed, waiting for user intervention
```

---

## 故障排查

### TQ 始终被占用
**原因**：另一个 Python 程序正在使用 TQ

**解决方案**：
1. 找到并停止占用 TQ 的程序
2. 或者重启通达信客户端

### TQ 初始化成功但无数据
**原因**：非交易时间，市场休市

**解决方案**：
- 正常现象，等待交易时间
- 或者使用测试数据源

### 程序启动后立即退出
**原因**：可能是 Python 环境问题或通达信客户端未启动

**解决方案**：
1. 确保通达信客户端已启动
2. 确保使用通达信自带的 Python 解释器
3. 检查日志文件查看详细错误

---

## 联系方式

如果测试过程中遇到问题，请提供：
1. 完整的日志输出
2. 通达信客户端状态（是否运行）
3. 是否有其他程序占用 TQ
4. 当前时间（是否交易时间）
