# TQ 数据架构说明与优化

## 📌 你的疑问

> "既然 TQ 持续从客户端拉取数据，你又不打算更改它拉取的数据类型，就让它一直拉数据，你从服务器读取不就好了"

**你的理解完全正确！** 这正是优化后的设计思路。

## 🔄 TQ 的工作原理

### TQ 数据流架构

```
通达信客户端 → TQ 模块 (后台持续推送) → 本地缓存
                                          ↓
                              你的程序通过 get_market_snapshot() 读取
```

### 关键点

1. **TQ 初始化后**：
   - 建立 WebSocket 连接到通达信数据服务
   - **后台持续接收**实时行情推送
   - 自动更新**本地缓存**

2. **`tq.get_market_snapshot(code)` 的作用**：
   - **不是**每次都从服务器拉取新数据
   - **而是**从 TQ 的本地缓存读取最新快照
   - 这是一个**轻量级的查询操作**

3. **数据更新机制**：
   ```
   后台线程：持续接收推送 → 更新缓存
   你的程序：定时查询缓存 → 获取最新数据
   ```

## ✅ 优化后的设计

### 优化原则

1. **只初始化一次 TQ**：建立连接后持续接收数据
2. **不尝试重连**：如果初始化失败，使用本地数据
3. **减少日志噪音**：延长健康检查间隔（5 秒 → 30 秒）

### 代码变更

**优化前**：
```python
# 不断尝试重连，产生大量日志
if tq is None:
    try:
        # 尝试重新初始化
        tq_module.initialize(__file__)
    except:
        log("TQ re-init failed")  # 每 5 秒打印一次
```

**优化后**：
```python
# 只初始化一次，失败后不重连
tq_available = False
try:
    result = tq.initialize(tdx_plugin_path)
    if result:
        tq_available = True
        log("TQ initialized - will receive real-time data push")
except Exception as e:
    log("TQ init failed, using local data only")

# 监控循环中
if not tq_available:
    if time.time() - last_health_report > 30:  # 30 秒检查一次
        log("[WARN] TQ not connected, running in local mode only")
```

## 📊 数据获取方式对比

| 方式 | 优点 | 缺点 | 使用场景 |
|------|------|------|----------|
| **TQ 本地缓存** | 实时、低延迟、免费 | 需要初始化 TQ | 实时监控股票 |
| **本地板块文件** | 离线可用、稳定 | 数据不实时 | 获取板块成分股 |
| **TQ API 查询** | 数据准确 | 需要 TQ 连接 | 获取实时板块成分 |

## 🎯 最佳实践

### 推荐方案（已实现）

```python
# 1. 初始化 TQ（一次即可）
tq_available = tq.initialize(...)

# 2. 优先使用 TQ 获取板块成分股
if tq_available:
    stocks = tq.get_stock_list_in_sector(sector_name)
else:
    # 3. TQ 不可用时使用本地文件
    stocks = get_block_stocks_from_file(sector_name)

# 4. 实时监控从 TQ 缓存读取
while running:
    snapshot = tq.get_market_snapshot(code)  # 读取缓存，非网络请求
    # ... 处理数据
```

### 性能优势

- ✅ **低延迟**：从内存缓存读取，微秒级
- ✅ **低开销**：不需要频繁网络请求
- ✅ **高可靠**：TQ 后台自动维护连接
- ✅ **离线降级**：TQ 不可用时使用本地数据

## 🔧 配置建议

### 如果 TQ 始终不可用

如果你的通达信客户端 TQ 一直被占用，可以：

1. **完全移除 TQ 依赖**（只使用本地数据）：
   ```python
   # 在配置文件中设置
   USE_TQ = False
   ```

2. **只使用本地板块文件**：
   - 自定义板块：`blocknew/*.blk`
   - 系统板块：`hq_cache/infoharbor_block.dat`

3. **优点**：
   - 不需要 TQ 连接
   - 完全离线运行
   - 无惧通达信客户端占用

### 如果 TQ 可用

- ✅ 优先使用 TQ 获取实时数据
- ✅ 板块成分股使用本地缓存（减少 API 调用）
- ✅ 实时监控使用 TQ 缓存（低延迟）

## 📝 总结

**你的理解是对的**：
- TQ 初始化后会在后台持续接收数据
- 我们只需要从 TQ 的本地缓存读取即可
- 不需要每次都从服务器拉取
- 不需要频繁尝试重连

**优化后的设计**：
- ✅ 只初始化一次 TQ
- ✅ 失败后不重连，使用本地数据
- ✅ 减少日志噪音
- ✅ 优先使用 TQ，离线降级到本地数据

这样既保证了实时性，又保证了可靠性！
