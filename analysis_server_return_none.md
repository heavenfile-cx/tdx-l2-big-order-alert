# 问题分析报告：TQ "server return none" 问题

## 问题症状
程序运行时频繁打印：
```
获取板块成分股错误：server return none
```

## 根本原因

### 1. BLOCK_NAME_MAP 映射导致的问题

**当前代码逻辑（第 365-375 行）：**
```python
mapped_expr = BLOCK_NAME_MAP.get(sector_expr, sector_expr)

file_stocks = get_block_stocks_from_file(mapped_expr)
if file_stocks:
    return file_stocks

file_stocks = get_block_stocks_from_file(sector_expr)
if file_stocks:
    return file_stocks
```

**问题：**
- 当 `sector_expr = "储能"` 时，`mapped_expr = "CN"`
- 先尝试读取 `CN.blk` 文件 ✓（成功）
- 但后续 TQ 调用时，使用的是**原始的中文名称** "储能"
- 所以 BLOCK_NAME_MAP 是**多余的**

### 2. TQ 服务端不支持自定义板块代码

**测试结果：**
```
储能 -> CN (映射)
  block_type=11: None stocks  ❌ TQ 不识别"CN"
  block_type=12: None stocks  ❌

储能 (原名)
  block_type=11: 838 stocks  ✓ TQ 识别"储能"
  block_type=12: 838 stocks  ✓
```

**结论：**
- TQ 服务端只识别**中文板块名称**或**标准板块代码**
- TQ 不识别自定义的板块代码（如 CN, DL, DXBXC 等）
- 自定义板块应该**只从本地文件读取**

### 3. "server return none" 不是错误

**当前代码（第 377-388 行）：**
```python
if tq_available and tq:
    try:
        tq_stocks = tq.get_stock_list_in_sector(sector_expr, block_type=11) or []
        if tq_stocks:
            log(f"Sector [{sector_expr}]: {len(tq_stocks)} stocks (from TQ)")
            return tq_stocks
        # ... 尝试 block_type=12
    except Exception as e:
        log(f"TQ get sector error: {e}")
```

**问题：**
- `tq.get_stock_list_in_sector()` 返回 `None` 时，TQ 内部会打印 `获取板块成分股错误：server return none`
- 这个错误信息是**TQ 模块打印的**，不是你的代码
- 你的代码已经用 `or []` 正确处理了 `None` 的情况
- 但 TQ 模块内部的日志无法控制

## 解决方案

### 方案 1：移除 BLOCK_NAME_MAP（推荐）

**修改内容：**
1. 删除 `BLOCK_NAME_MAP` 字典
2. 直接使用原始板块名称
3. 自定义板块从本地文件读取
4. 标准板块让 TQ 自动识别

**优点：**
- 简化代码逻辑
- 避免 TQ 返回 None 的日志噪音
- 更直观，板块名称一目了然

### 方案 2：保留 BLOCK_NAME_MAP，但优化使用方式

**修改内容：**
1. BLOCK_NAME_MAP 只用于**本地文件名映射**
2. TQ 调用时使用原始中文名称
3. 添加日志级别控制

### 方案 3：控制 TQ 模块的日志输出

**问题：**
- `获取板块成分股错误：server return none` 是 TQ 模块打印的
- 需要通过某种方式抑制这个日志

**可能的方法：**
1. 检查 TQ 模块是否有日志级别配置
2. 重定向 stdout/stderr（不推荐）
3. 修改 TQ 模块代码（如果可以访问）

## 推荐实施方案

**步骤 1：移除 BLOCK_NAME_MAP**
```python
# 删除第 46-60 行的 BLOCK_NAME_MAP

# 修改 get_sector_stocks 函数
def get_sector_stocks(sector_expr, tq_available=False):
    global tq
    
    stocks = []
    
    sector_expr = sector_expr.strip()
    if not sector_expr:
        return stocks
    
    sector_expr = sector_expr.replace('（', '(').replace('）', ')')
    
    if sector_expr.lower() in ['and', 'or']:
        return stocks
    
    # 直接读取本地文件（不映射）
    file_stocks = get_block_stocks_from_file(sector_expr)
    if file_stocks:
        log(f"Sector [{sector_expr}]: {len(file_stocks)} stocks (from file)")
        return file_stocks
    
    # 尝试 TQ
    if tq_available and tq:
        try:
            tq_stocks = tq.get_stock_list_in_sector(sector_expr, block_type=11) or []
            if tq_stocks:
                log(f"Sector [{sector_expr}]: {len(tq_stocks)} stocks (from TQ)")
                return tq_stocks
            tq_stocks = tq.get_stock_list_in_sector(sector_expr, block_type=12) or []
            if tq_stocks:
                log(f"Sector [{sector_expr}]: {len(tq_stocks)} stocks (from TQ)")
                return tq_stocks
        except Exception as e:
            log(f"TQ get sector error: {e}")
    
    # ... 其余逻辑不变
```

**步骤 2：添加配置验证**

在 `load_config()` 函数中添加：
```python
def load_config():
    # ... 现有代码 ...
    
    for sector in sectors:
        if sector.strip():
            # 验证板块是否存在
            file_stocks = get_block_stocks_from_file(sector)
            if not file_stocks:
                # 尝试 TQ
                if tq:
                    tq_stocks = tq.get_stock_list_in_sector(sector, block_type=11) or []
                    if not tq_stocks:
                        log(f"[WARN] Sector '{sector}' not found in local files or TQ")
```

**步骤 3：优化日志**

区分不同级别的日志：
- `INFO`: 正常加载板块
- `WARN`: 板块不存在，但程序继续运行
- `ERROR`: 真正的错误（如 TQ 连接失败）

## 测试验证

运行测试脚本 `test_tq_sector.py` 验证：
1. 所有中文板块名称都能被 TQ 识别
2. 自定义板块代码返回 None（预期行为）
3. 本地文件读取正常工作

## 总结

**核心问题：**
- BLOCK_NAME_MAP 是多余的，导致 TQ 返回 None
- TQ 模块打印的"server return none"日志造成误导
- 程序逻辑本身是正确的（已经处理了 None 的情况）

**最佳实践：**
1. 自定义板块 → 本地文件读取
2. 标准板块 → TQ 自动识别
3. 不需要中间的映射层
