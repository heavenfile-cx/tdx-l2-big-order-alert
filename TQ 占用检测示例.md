# TQ 占用检测示例

## 📋 功能说明

当 TQ 初始化失败时，程序会自动检测是哪个进程占用了 TQ，并输出详细信息。

## 🔍 示例日志

### 场景 1：被另一个 Python 程序占用

```
[DDYJ 大单监控] 正在初始化 TQ...
[DDYJ 大单监控] TQ initialize result: False
[DDYJ 大单监控] ❌ TQ initialize returned False - TQ 可能已被其他程序占用
[DDYJ 大单监控] ⚠️ TQ 已被其他程序占用！
[DDYJ 大单监控] 正在查找占用 TQ 的进程...
[DDYJ 大单监控] 🔍 发现 1 个可能的占用进程:
[DDYJ 大单监控]   [1] PID=12345
[DDYJ 大单监控]       程序：python C:\Users\Administrator\Documents\trae_projects\L2 DLL\other_monitor.py
[DDYJ 大单监控] 💡 建议：检查是否有其他监控程序正在运行，或者重启通达信客户端
```

### 场景 2：被通达信客户端占用

```
[DDYJ 大单监控] 正在初始化 TQ...
[DDYJ 大单监控] TQ init failed: TQ 数据接口初始化失败或已有同名策略运行
[DDYJ 大单监控] ❌ TQ init failed: TQ 数据接口初始化失败或已有同名策略运行
[DDYJ 大单监控] ⚠️ TQ 已被其他程序占用！
[DDYJ 大单监控] 正在查找占用 TQ 的进程...
[DDYJ 大单监控] 未发现其他 Python 监控进程
[DDYJ 大单监控] 可能是通达信客户端本身占用了 TQ
[DDYJ 大单监控] 💡 建议：检查是否有其他监控程序正在运行，或者重启通达信客户端
```

### 场景 3：多个程序同时运行

```
[DDYJ 大单监控] 正在初始化 TQ...
[DDYJ 大单监控] TQ initialize result: False
[DDYJ 大单监控] ❌ TQ initialize returned False - TQ 可能已被其他程序占用
[DDYJ 大单监控] ⚠️ TQ 已被其他程序占用！
[DDYJ 大单监控] 正在查找占用 TQ 的进程...
[DDYJ 大单监控] 🔍 发现 3 个可能的占用进程:
[DDYJ 大单监控]   [1] PID=12345
[DDYJ 大单监控]       程序：python C:\Users\Administrator\Documents\trae_projects\L2 DLL\ddyj_monitor_l2_full.py
[DDYJ 大单监控]   [2] PID=12346
[DDYJ 大单监控]       程序：python C:\Users\Administrator\Documents\trae_projects\L2 DLL\data_collector.py
[DDYJ 大单监控]   [3] PID=12347
[DDYJ 大单监控]       程序：python C:\Users\Administrator\Documents\trae_projects\L2 DLL\analysis_tool.py
[DDYJ 大单监控] 💡 建议：检查是否有其他监控程序正在运行，或者重启通达信客户端
```

## 🎯 如何解读日志

### 日志格式说明

```
[程序名称] 消息内容
```

**程序名称示例**：
- `DDYJ 大单监控` - 本程序
- `L2 数据收集器` - 其他程序
- `通达信分析工具` - 其他程序

### 关键信息

1. **谁在初始化 TQ**：
   ```
   [DDYJ 大单监控] 正在初始化 TQ...
   ```

2. **初始化结果**：
   ```
   [DDYJ 大单监控] TQ initialize result: False
   ```

3. **谁占用了 TQ**：
   ```
   [DDYJ 大单监控] 🔍 发现 1 个可能的占用进程:
   [DDYJ 大单监控]   [1] PID=12345
   [DDYJ 大单监控]       程序：python other_monitor.py
   ```

## 🔧 如何使用

### 1. 在你的程序中添加标识

```python
# 设置程序标识
PROGRAM_NAME = "你的程序名称"
PROGRAM_VERSION = "v1.0"
```

### 2. 添加占用检测函数

```python
def log_tq_occupied_by():
    """记录 TQ 被哪个程序占用了"""
    log(f"[{PROGRAM_NAME}] ⚠️ TQ 已被其他程序占用！")
    log(f"[{PROGRAM_NAME}] 正在查找占用 TQ 的进程...")
    
    try:
        import psutil
        
        found_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if 'python' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if any(keyword in cmdline.lower() for keyword in ['ddyj', 'monitor', 'tdx', '通达信', 'tq']):
                        found_processes.append({
                            'pid': proc.info['pid'],
                            'cmdline': cmdline
                        })
            except:
                pass
        
        if found_processes:
            log(f"[{PROGRAM_NAME}] 🔍 发现 {len(found_processes)} 个可能的占用进程:")
            for i, proc in enumerate(found_processes, 1):
                log(f"[{PROGRAM_NAME}]   [{i}] PID={proc['pid']}")
                log(f"[{PROGRAM_NAME}]       程序：{proc['cmdline'][:150]}")
        else:
            log(f"[{PROGRAM_NAME}] 未发现其他 Python 监控进程")
            log(f"[{PROGRAM_NAME}] 可能是通达信客户端本身占用了 TQ")
    
    except Exception as e:
        log(f"[{PROGRAM_NAME}] 无法检测占用进程：{e}")
    
    log(f"[{PROGRAM_NAME}] 💡 建议：检查是否有其他监控程序正在运行，或者重启通达信客户端")
```

### 3. 在 TQ 初始化失败后调用

```python
try:
    from tqcenter import tq
    log(f"[{PROGRAM_NAME}] 正在初始化 TQ...")
    result = tq.initialize(tdx_plugin_path)
    
    if not result:
        log(f"[{PROGRAM_NAME}] ❌ TQ initialize returned False - TQ 可能已被其他程序占用")
        log_tq_occupied_by()  # 调用占用检测
        tq = None
        tq_available = False
        
except Exception as e:
    log(f"[{PROGRAM_NAME}] ❌ TQ init failed: {e}")
    log_tq_occupied_by()  # 调用占用检测
    tq = None
    tq_available = False
```

## 📊 预期效果

### 修改前（无标识）

```
TQ init failed
TQ init failed
TQ init failed
... (不知道是谁在占用，也不知道该怎么办)
```

### 修改后（有标识）

```
[DDYJ 大单监控] 正在初始化 TQ...
[DDYJ 大单监控] ❌ TQ initialize returned False - TQ 可能已被其他程序占用
[DDYJ 大单监控] 🔍 发现 1 个可能的占用进程:
[DDYJ 大单监控]   [1] PID=12345
[DDYJ 大单监控]       程序：python other_monitor.py
[DDYJ 大单监控] 💡 建议：检查是否有其他监控程序正在运行
```

**效果对比**：
- ✅ 知道是谁在初始化 TQ
- ✅ 知道是谁占用了 TQ
- ✅ 知道该怎么解决
- ✅ 不会无脑修改代码

## 🎯 最佳实践

1. **每个程序都应该有唯一标识**
   ```python
   PROGRAM_NAME = "DDYJ 大单监控"  # 唯一标识
   PROGRAM_VERSION = "v2.0"
   ```

2. **所有日志都带上标识**
   ```python
   log(f"[{PROGRAM_NAME}] 消息内容")
   ```

3. **TQ 失败时调用占用检测**
   ```python
   if not result:
       log_tq_occupied_by()
   ```

4. **不要频繁重连**
   ```python
   # ❌ 不要这样做
   while True:
       if tq is None:
           tq.initialize(__file__)
   
   # ✅ 应该这样做
   if not tq_available:
       log(f"[{PROGRAM_NAME}] TQ not connected, using local data")
   ```

---

**让每个程序都有迹可循，和平共存！** 🚀
