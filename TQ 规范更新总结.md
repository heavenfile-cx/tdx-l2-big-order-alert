# TQ 规范更新总结

## 📋 更新内容

### 1. 添加程序标识机制 ✅

**每个程序都有唯一标识，让其他程序知道是谁在占用 TQ**

```python
# 程序标识（让其他程序知道是谁在占用 TQ）
PROGRAM_NAME = "DDYJ 大单监控"
PROGRAM_VERSION = "v2.0"
```

**所有日志都带上程序标识**：
```python
log(f"[{PROGRAM_NAME}] 正在初始化 TQ...")
log(f"[{PROGRAM_NAME}] TQ initialized successfully")
log(f"[{PROGRAM_NAME}] ❌ TQ initialize returned False")
```

### 2. 添加 TQ 占用检测 ✅

**当 TQ 初始化失败时，自动检测是哪个进程占用了 TQ**

```python
def log_tq_occupied_by():
    """记录 TQ 被哪个程序占用了"""
    log(f"[{PROGRAM_NAME}] ⚠️ TQ 已被其他程序占用！")
    log(f"[{PROGRAM_NAME}] 正在查找占用 TQ 的进程...")
    
    import psutil
    # 查找所有 Python 进程
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        if 'python' in proc.info['name'].lower():
            cmdline = ' '.join(proc.info['cmdline'] or [])
            if any(keyword in cmdline.lower() for keyword in ['ddyj', 'monitor', 'tdx', '通达信', 'tq']):
                log(f"[{PROGRAM_NAME}] 🔍 发现占用进程：PID={proc.info['pid']}")
                log(f"    程序：{cmdline[:150]}")
```

### 3. 修改主程序 ✅

**ddyj_monitor_l2_full.py 已更新**：
- ✅ 添加程序标识 `PROGRAM_NAME` 和 `PROGRAM_VERSION`
- ✅ 所有日志输出都带上前缀 `[PROGRAM_NAME]`
- ✅ TQ 初始化失败时调用 `log_tq_occupied_by()`
- ✅ 只显示一次初始化失败，不再频繁重试

---

## 📖 相关文档

### 1. [TQ 使用规范与最佳实践.md](TQ 使用规范与最佳实践.md)
**完整技术文档**，包含：
- ✅ 问题背景分析
- ✅ TQ 初始化规范（带标识）
- ✅ TQ 占用检测机制
- ✅ 健康监控逻辑
- ✅ 本地降级方案
- ✅ 完整代码示例

### 2. [TQ 初始化规范（简化版）.md](TQ 初始化规范（简化版）.md)
**快速行动指南**，包含：
- ✅ 3 步快速修改指南
- ✅ 程序标识设置
- ✅ 占用检测方法
- ✅ 修改前后对比

### 3. [TQ 占用检测示例.md](TQ 占用检测示例.md)
**日志输出示例**，包含：
- ✅ 3 种占用场景的日志示例
- ✅ 如何解读日志
- ✅ 如何使用占用检测
- ✅ 最佳实践建议

---

## 🎯 核心改进

### 改进前 ❌

```
TQ init failed
TQ init failed
TQ init failed
... (不知道是谁在占用，也不知道该怎么办)
```

**问题**：
- ❌ 没有程序标识，不知道谁在初始化
- ❌ 没有占用检测，不知道谁在占用
- ❌ 频繁重试，产生大量日志
- ❌ 无脑修改代码，问题依然存在

### 改进后 ✅

```
[DDYJ 大单监控] 正在初始化 TQ...
[DDYJ 大单监控] ❌ TQ initialize returned False - TQ 可能已被其他程序占用
[DDYJ 大单监控] ⚠️ TQ 已被其他程序占用！
[DDYJ 大单监控] 正在查找占用 TQ 的进程...
[DDYJ 大单监控] 🔍 发现 1 个可能的占用进程:
[DDYJ 大单监控]   [1] PID=12345
[DDYJ 大单监控]       程序：python other_monitor.py
[DDYJ 大单监控] 💡 建议：检查是否有其他监控程序正在运行
```

**优势**：
- ✅ 有程序标识，知道谁在初始化
- ✅ 有占用检测，知道谁在占用
- ✅ 只初始化一次，不频繁重试
- ✅ 根据日志精准定位问题

---

## 📋 其他程序需要做的修改

### 1. 设置程序标识

```python
PROGRAM_NAME = "你的程序名称"  # 例如："L2 数据收集器"
PROGRAM_VERSION = "v1.0"
```

### 2. 修改日志输出

```python
# 所有日志都带上前缀
log(f"[{PROGRAM_NAME}] 消息内容")
```

### 3. 添加占用检测函数

复制 `log_tq_occupied_by()` 函数到你的程序

### 4. 在 TQ 初始化失败后调用

```python
if not result:
    log(f"[{PROGRAM_NAME}] ❌ TQ initialize returned False")
    log_tq_occupied_by()  # 调用占用检测
```

---

## 🎯 预期效果

### 多程序共存场景

```
程序 A（DDYJ 大单监控）:
  [DDYJ 大单监控] 正在初始化 TQ...
  [DDYJ 大单监控] TQ initialized successfully - 正在接收实时数据

程序 B（L2 数据收集器）:
  [L2 数据收集器] 正在初始化 TQ...
  [L2 数据收集器] ❌ TQ initialize returned False
  [L2 数据收集器] 🔍 发现占用进程：PID=12345 (DDYJ 大单监控)
  [L2 数据收集器] 使用本地数据模式运行

程序 C（通达信分析工具）:
  [通达信分析工具] 正在初始化 TQ...
  [通达信分析工具] ❌ TQ initialize returned False
  [通达信分析工具] 🔍 发现占用进程：PID=12345 (DDYJ 大单监控)
  [通达信分析工具] 使用本地数据模式运行
```

**结果**：
- ✅ 每个程序都有标识，一目了然
- ✅ 知道谁在占用 TQ，不会误改代码
- ✅ 和平共存，互相不干扰
- ✅ 资源得到合理利用

---

## 📞 分享指南

### 给其他程序开发者的信息

**快速版本**：
> "请查看 `TQ 初始化规范（简化版）.md`，按照 3 步修改你的程序，添加程序标识和占用检测。这样我们的程序就能和平共存，不会互相占用 TQ 了。"

**完整版本**：
> "请查看 `TQ 使用规范与最佳实践.md`，了解完整的 TQ 使用规范。重点：
> 1. 设置程序标识 `PROGRAM_NAME`
> 2. 所有日志带上前缀 `[PROGRAM_NAME]`
> 3. 添加占用检测函数 `log_tq_occupied_by()`
> 4. TQ 失败后不要重连，使用本地数据"

---

## 📊 修改统计

| 文件 | 修改内容 | 状态 |
|------|----------|------|
| `ddyj_monitor_l2_full.py` | 添加程序标识、占用检测 | ✅ 已完成 |
| `TQ 使用规范与最佳实践.md` | 添加标识和检测规范 | ✅ 已完成 |
| `TQ 初始化规范（简化版）.md` | 添加标识和检测说明 | ✅ 已完成 |
| `TQ 占用检测示例.md` | 新增示例文档 | ✅ 已完成 |

---

**让每个程序都有迹可循，和平共存！** 🚀

**最后更新**: 2026-03-17  
**版本**: v2.0
