# TQ 初始化规范（简化版）

## ⚠️ 重要：请立即修改你的程序

### 问题
你的程序正在占用 TQ 连接，导致其他程序无法初始化 TQ。

### 解决方案（3 步）

#### 1️⃣ 设置程序标识并初始化 TQ

**必须添加程序标识**（让其他程序知道是谁在占用）：

```python
# 每个程序都应该有唯一标识
PROGRAM_NAME = "你的程序名称"  # 例如："DDYJ 大单监控"、"L2 数据收集器"
PROGRAM_VERSION = "v1.0"

# 全局变量
tq = None
tq_available = False

# 初始化（只在程序启动时执行一次）
try:
    from tqcenter import tq
    print(f"[{PROGRAM_NAME}] 正在初始化 TQ...")  # 让其他程序看到是谁在初始化
    
    result = tq.initialize(__file__)
    if result:
        tq_available = True
        print(f"[{PROGRAM_NAME}] TQ 初始化成功 - 正在接收实时数据")
    else:
        print(f"[{PROGRAM_NAME}] TQ 初始化失败 - 返回 False")
        print(f"[{PROGRAM_NAME}] ⚠️ TQ 可能已被其他程序占用")
        tq = None
except Exception as e:
    print(f"[{PROGRAM_NAME}] TQ 初始化失败 - {e}")
    print(f"[{PROGRAM_NAME}] ⚠️ TQ 可能已被其他程序占用")
    tq = None
```

#### 2️⃣ 添加 TQ 占用检测（重要！）

**当 TQ 初始化失败时，记录是哪个程序在占用**（自动排除自己）：

```python
def log_tq_occupied_by():
    """记录 TQ 被哪个程序占用了"""
    import psutil
    import os
    
    print(f"[{PROGRAM_NAME}] ⚠️ TQ 已被其他程序占用！")
    print(f"[{PROGRAM_NAME}] 正在查找占用 TQ 的进程...")
    
    # 获取当前进程 PID（排除自己）
    current_pid = os.getpid()
    
    # 查找所有 Python 进程
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            # 跳过自己
            if proc.info['pid'] == current_pid:
                continue
            
            if 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline'] or [])
                # 查找包含监控相关的进程
                if any(keyword in cmdline.lower() for keyword in ['ddyj', 'monitor', 'tdx', '通达信', 'tq']):
                    print(f"[{PROGRAM_NAME}] 🔍 发现占用进程：PID={proc.info['pid']}")
                    print(f"    程序：{cmdline[:200]}")
        except:
            pass
    
    print(f"[{PROGRAM_NAME}] 💡 建议：检查是否有其他监控程序正在运行")

# 在 TQ 初始化失败后调用
if not tq_available:
    log_tq_occupied_by()  # 告诉用户是谁在占用 TQ
```

**关键点**：
- ✅ 自动排除当前进程（自己）
- ✅ 只显示其他占用 TQ 的程序
- ✅ 如果没有其他程序，提示可能是通达信客户端占用

#### 2️⃣ 失败后不要重连

**删除这样的代码** ❌：
```python
while True:
    if tq is None:
        try:
            tq.initialize(__file__)  # ❌ 不要这样做！
        except:
            print("TQ 重连失败")
```

**改成这样** ✅：
```python
while True:
    if not tq_available:
        # 每 30 秒记录一次即可
        if time.time() - last_log > 30:
            print("TQ 未连接，使用本地数据")
            last_log = time.time()
        continue
```

#### 3️⃣ 添加 TQ 健康监控（可选）

```python
# 每 5 秒检查一次数据是否变化
# 如果所有股票数据都不变，说明 TQ 可能有问题
# 发送警报，等待用户处理
```

---

## 📋 修改后效果

**修改前**（频繁重连，占用 TQ）：
```
[12:00:00] TQ 初始化失败，重试...
[12:00:05] TQ 初始化失败，重试...
[12:00:10] TQ 初始化失败，重试...
... (持续占用 TQ，其他程序无法使用)
```

**修改后**（只初始化一次，不重连）：
```
[12:00:00] TQ 初始化失败，使用本地数据
[12:00:00] 程序正常运行
[12:00:30] TQ 未连接，使用本地数据
[12:01:00] TQ 未连接，使用本地数据
... (不占用 TQ，其他程序可以正常使用)
```

---

## 🎯 目标

让多个程序和平共存：
- **程序 A**（主监控）：成功初始化 TQ，接收实时数据 ✅
- **程序 B**（你的程序）：TQ 失败，使用本地数据 ✅
- **程序 C**（其他工具）：TQ 失败，使用本地数据 ✅

---

## 📖 完整文档

详细实现请参考：`TQ 使用规范与最佳实践.md`

---

**立即修改，让大家都好用！** 🚀
