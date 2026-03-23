# TQ 使用规范与最佳实践

## 📋 问题背景

多个 Python 程序同时使用通达信 TQ 模块时，会出现以下问题：

1. **TQ 单例模式**：TQ 模块不允许同名策略重复初始化
2. **资源占用**：一个程序占用 TQ 后，其他程序无法初始化
3. **频繁重试**：程序不断尝试重连 TQ，产生大量错误日志
4. **资源浪费**：多个程序同时初始化 TQ，造成资源浪费

## 🎯 解决方案

**核心原则**：
- ✅ **只初始化一次**：程序启动时尝试初始化 TQ
- ✅ **失败不重连**：初始化失败后，使用本地数据模式
- ✅ **健康监控**：通过数据变化检测 TQ 状态
- ✅ **自动降级**：TQ 不可用时自动切换到本地模式

---

## 📖 TQ 使用规范

### 1. TQ 初始化（只在启动时）

**错误做法 ❌**：
```python
# 不要这样做！
while True:
    if tq is None:
        try:
            tq.initialize(__file__)  # 不断尝试重连
        except:
            log("TQ init failed")  # 产生大量日志
```

**正确做法 ✅**：
```python
# 推荐做法
# 1. 设置程序标识（重要！让其他程序知道是谁在占用 TQ）
PROGRAM_NAME = "DDYJ 大单监控"  # 每个程序都应该有唯一标识
PROGRAM_VERSION = "v1.0"

tq_available = False
try:
    from tqcenter import tq
    # 2. 记录日志，让其他程序知道谁在尝试初始化
    log(f"[{PROGRAM_NAME}] 正在初始化 TQ...")
    
    result = tq.initialize(tdx_plugin_path)
    if result:
        tq_available = True
        log(f"[{PROGRAM_NAME}] TQ initialized successfully - 正在接收实时数据")
    else:
        log(f"[{PROGRAM_NAME}] TQ init failed, using local data only")
        tq = None
except Exception as e:
    log(f"[{PROGRAM_NAME}] TQ init failed: {e}, using local data only")
    tq = None

# 后续不再尝试重连
```

### 2. TQ 占用检测（重要！）

**当 TQ 初始化失败时，记录占用信息**：

```python
def log_tq_occupied_by():
    """记录 TQ 被哪个程序占用了"""
    import psutil
    import os
    
    log(f"[{PROGRAM_NAME}] ⚠️ TQ 已被其他程序占用！")
    log(f"[{PROGRAM_NAME}] 正在查找占用 TQ 的进程...")
    
    # 查找所有 Python 进程
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower():
                cmdline = ' '.join(proc.info['cmdline'] or [])
                if 'ddyj' in cmdline.lower() or 'monitor' in cmdline.lower():
                    log(f"[{PROGRAM_NAME}] 发现可能的占用进程：PID={proc.info['pid']}, 命令={cmdline[:100]}")
        except:
            pass
    
    log(f"[{PROGRAM_NAME}] 建议：检查是否有其他监控程序正在运行")
```

**使用示例**：
```python
try:
    from tqcenter import tq
    log(f"[{PROGRAM_NAME}] 正在初始化 TQ...")
    result = tq.initialize(tdx_plugin_path)
    
    if not result:
        log(f"[{PROGRAM_NAME}] ❌ TQ 初始化失败 - 返回 False")
        log_tq_occupied_by()  # 记录占用信息
        tq = None
        tq_available = False
        
except Exception as e:
    log(f"[{PROGRAM_NAME}] ❌ TQ 初始化失败 - {e}")
    log_tq_occupied_by()  # 记录占用信息
    tq = None
    tq_available = False
```

### 2. TQ 健康监控

**核心逻辑**：
- 每 0.1 秒轮询所有股票
- 记录每只股票的数据指纹（价格 + 成交量）
- 每 5 秒检查一次：**只要有任何股票数据变化** → TQ 正常
- **所有股票数据都不变** → TQ 故障 → 连续 10 次（50 秒）后报警

**实现代码**：
```python
# 全局变量
tq_last_check_time = 0
tq_consecutive_failures = 0
TQ_CHECK_INTERVAL = 5      # 每 5 秒检查一次
TQ_MAX_FAILURES = 10       # 连续失败 10 次后报警
last_snapshot_data = {}    # 记录每只股票的数据指纹

def check_tq_health_global():
    """全局 TQ 健康检查"""
    global tq_last_check_time, tq_consecutive_failures, last_snapshot_data
    
    now = time.time()
    
    # 检查是否到了检查时间
    if now - tq_last_check_time < TQ_CHECK_INTERVAL:
        return True  # 还没到检查时间
    
    # 遍历所有已监控的股票
    any_data_changed = False
    for code, last_key in last_snapshot_data.items():
        snapshot = tq.get_market_snapshot(code)
        if not snapshot:
            continue
        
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
            log("[TQ HEALTH] Too many failures, TQ may be broken")
            return False
        
        return True
```

### 3. 主循环逻辑

**推荐结构**：
```python
while running:
    # 1. 检查交易时间
    if not check_time_valid():
        time.sleep(60)
        continue
    
    # 2. 轮询间隔
    time.sleep(POLL_INTERVAL)  # 0.1 秒
    
    # 3. TQ 不可用时，只记录日志
    if not tq_available or tq is None:
        if time.time() - last_health_report > health_check_interval:
            log(f"[WARN] TQ not connected, running in local mode only")
            last_health_report = time.time()
        continue
    
    # 4. TQ 可用，正常处理数据
    for code in TARGET_STOCKS:
        snapshot = tq.get_market_snapshot(code)
        
        # 记录数据用于健康检查
        current_key = f"{code}_{snapshot.get('last_price', 0)}_{snapshot.get('volume', 0)}"
        last_snapshot_data[code] = current_key
        
        # TQ 健康检查（每 5 秒一次）
        if not tq_health_checked:
            tq_health_checked = True
            if not check_tq_health_global():
                # TQ 故障，发送警报
                send_tq_alert("TQ 数据异常，请检查网络或重启通达信客户端")
                log("[TQ HEALTH] Waiting for user intervention")
                time.sleep(60)  # 等待用户处理
                continue
        
        # 正常处理数据
        process_snapshot(code, snapshot)
```

### 4. 本地数据降级

**当 TQ 不可用时，使用本地数据源**：

```python
def get_block_stocks_from_file(block_name):
    """从本地文件读取板块成分股"""
    stocks = []
    block_dir = os.path.join(TDX_DIR, "blocknew")
    
    # 自定义板块
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    
    # 系统板块（概念/行业/地域）
    if not os.path.exists(blk_path) and block_name in BLOCK_FILE_MAP:
        file_code = BLOCK_FILE_MAP[block_name]
        if file_code.startswith('GN') or file_code.startswith('HY') or file_code.startswith('DQ'):
            # 从 infoharbor_block.dat 解析
            return get_system_block_stocks_from_infoharbor(file_code)
        else:
            blk_path = os.path.join(block_dir, f"{file_code}.blk")
    
    # 读取 .blk 文件
    if os.path.exists(blk_path):
        with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()
        # 解析股票代码...
    
    return stocks

def get_system_block_stocks_from_infoharbor(block_code):
    """从 infoharbor_block.dat 解析系统板块"""
    # 实现解析逻辑...
    pass
```

---

## 📊 完整示例代码

```python
# DDYJ Monitor L2 - TQ 使用规范示例

import sys
import os
import time

sys.path.insert(0, r"D:\new_tdx64\PYPlugins")

# ==================== 配置参数 ====================
TDX_DIR = r"D:\new_tdx64"
POLL_INTERVAL = 0.1  # 轮询间隔

# TQ 健康监控配置
TQ_CHECK_INTERVAL = 5      # 每 5 秒检查一次
TQ_MAX_FAILURES = 10       # 连续失败 10 次后报警

# 全局状态
tq = None
tq_available = False
running = True

# TQ 健康监控
tq_last_check_time = 0
tq_consecutive_failures = 0
last_snapshot_data = {}

# ==================== TQ 初始化（只执行一次） ====================
def init_tq():
    """初始化 TQ（只在程序启动时执行一次）"""
    global tq, tq_available
    
    log("Initializing TQ...")
    
    try:
        from tqcenter import tq
        tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
        result = tq.initialize(tdx_plugin_path)
        
        if result:
            log("TQ initialized successfully - will receive real-time data push")
            tq_available = True
            return True
        else:
            log("TQ initialize returned False, using local data only")
            tq = None
            return False
            
    except Exception as e:
        log(f"TQ init failed: {e}, using local data only")
        tq = None
        return False

# ==================== TQ 健康监控 ====================
def check_tq_health_global():
    """全局 TQ 健康检查"""
    global tq_last_check_time, tq_consecutive_failures, last_snapshot_data
    
    now = time.time()
    
    # 检查是否到了检查时间
    if now - tq_last_check_time < TQ_CHECK_INTERVAL:
        return True
    
    # 遍历所有已监控的股票
    any_data_changed = False
    for code, last_key in last_snapshot_data.items():
        snapshot = tq.get_market_snapshot(code)
        if not snapshot:
            continue
        
        current_key = f"{code}_{snapshot.get('last_price', 0)}_{snapshot.get('volume', 0)}"
        
        if last_key != current_key:
            any_data_changed = True
            last_snapshot_data[code] = current_key
            break
    
    tq_last_check_time = now
    
    if any_data_changed:
        tq_consecutive_failures = 0
        return True
    else:
        tq_consecutive_failures += 1
        log(f"[TQ HEALTH] All stocks data not updating, failures: {tq_consecutive_failures}/{TQ_MAX_FAILURES}")
        
        if tq_consecutive_failures >= TQ_MAX_FAILURES:
            log("[TQ HEALTH] Too many failures, TQ may be broken")
            return False
        
        return True

def send_tq_alert(msg):
    """发送 TQ 故障预警"""
    log(f"[TQ ALERT] {msg}")
    # 发送到飞书/微信等
    # send_feishu(msg)

# ==================== 本地数据源 ====================
def get_block_stocks_from_file(block_name):
    """从本地文件读取板块成分股（TQ 不可用时使用）"""
    stocks = []
    block_dir = os.path.join(TDX_DIR, "T0002", "blocknew")
    
    # 尝试读取 .blk 文件
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    
    if os.path.exists(blk_path):
        with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()
        
        # 解析股票代码
        codes = [line.strip() for line in content.split('\n') if line.strip()]
        for code in codes:
            if len(code) >= 6:
                stock_code = code[:6]
                market = "SH" if stock_code.startswith("6") else "SZ"
                stocks.append(f"{stock_code}.{market}")
    
    return stocks

# ==================== 主循环 ====================
def main_loop():
    """主监控循环"""
    global running
    
    # 1. 初始化 TQ（只执行一次）
    init_tq()
    
    # 2. 加载配置
    load_config()
    
    log(f"Monitoring {len(TARGET_STOCKS)} stocks (polling {POLL_INTERVAL}s)")
    log(f"TQ status: {'Available' if tq_available else 'Not available'}")
    
    last_health_report = time.time()
    health_check_interval = 30
    
    log("Starting monitoring loop...")
    
    while running:
        try:
            # 检查交易时间
            if not check_time_valid():
                time.sleep(60)
                continue
            
            # 轮询间隔
            time.sleep(POLL_INTERVAL)
            
            # TQ 不可用时，只记录日志
            if not tq_available or tq is None:
                if time.time() - last_health_report > health_check_interval:
                    log(f"[WARN] TQ not connected, running in local mode only")
                    last_health_report = time.time()
                continue
            
            # TQ 可用，正常处理数据
            data_received = False
            check_count = 0
            tq_health_checked = False
            
            for code in TARGET_STOCKS:
                try:
                    snapshot = tq.get_market_snapshot(code)
                    if not snapshot:
                        continue
                    
                    # 记录数据用于健康检查
                    current_key = f"{code}_{snapshot.get('last_price', 0)}_{snapshot.get('volume', 0)}"
                    last_snapshot_data[code] = current_key
                    
                    # TQ 健康检查（每 5 秒一次）
                    if not tq_health_checked:
                        tq_health_checked = True
                        if not check_tq_health_global():
                            # TQ 故障，发送警报
                            send_tq_alert("TQ 数据异常，请检查网络或重启通达信客户端")
                            log("[TQ HEALTH] Waiting for user intervention")
                            time.sleep(60)
                            continue
                    
                    check_count += 1
                    
                    # 正常处理数据
                    process_snapshot(code, snapshot)
                    data_received = True
                
                except Exception as e:
                    log(f"Error processing {code}: {e}")
            
            if data_received:
                if time.time() - last_health_report > health_check_interval:
                    log(f"[DEBUG] Data OK, checked: {check_count}")
                    last_health_report = time.time()
        
        except Exception as e:
            log(f"Loop error: {e}")
            time.sleep(5)

# ==================== 程序入口 ====================
if __name__ == "__main__":
    try:
        main_loop()
    except KeyboardInterrupt:
        log("Program stopped by user")
        running = False
```

---

## 🔍 日志模式对比

### 旧模式（频繁重连）❌

```
[12:00:00] TQ init failed, retrying...
[12:00:05] TQ init failed, retrying...
[12:00:10] TQ init failed, retrying...
[12:00:15] TQ init failed, retrying...
[12:00:20] TQ init failed, retrying...
... (每 5 秒一次，持续产生日志)
```

### 新模式（只初始化一次）✅

```
[12:00:00] TQ init failed: TQ 数据接口初始化失败，using local data only
[12:00:00] TQ status: Not available
[12:00:00] Starting monitoring loop...
[12:00:30] [WARN] TQ not connected, running in local mode only
[12:01:00] [WARN] TQ not connected, running in local mode only
[12:01:30] [WARN] TQ not connected, running in local mode only
... (每 30 秒一次，安静运行)
```

---

## 📋 迁移检查清单

如果你的程序需要适配这个规范，请检查：

- [ ] **移除所有重连逻辑**：只在启动时初始化一次 TQ
- [ ] **添加健康监控**：通过数据变化检测 TQ 状态
- [ ] **添加本地降级**：TQ 不可用时使用本地数据
- [ ] **减少日志噪音**：失败后不重连，只记录警告
- [ ] **添加用户警报**：TQ 故障时发送通知，等待用户介入

---

## 🎯 预期效果

**多程序共存场景**：

```
程序 A（主监控）：
  - 成功初始化 TQ
  - 持续接收实时数据
  - 正常工作 ✅

程序 B（辅助工具）：
  - TQ 初始化失败
  - 自动切换到本地模式
  - 使用本地数据源 ✅

程序 C（数据分析）：
  - TQ 初始化失败
  - 自动切换到本地模式
  - 使用本地数据源 ✅
```

**结果**：
- ✅ 多个程序和平共存
- ✅ 不会频繁尝试重连
- ✅ 不会产生大量错误日志
- ✅ 资源得到合理利用

---

## 📞 联系与支持

如有问题，请参考以下文档：
- `TQ 健康监控机制.md` - 详细的技术实现
- `TQ 健康监控测试指南.md` - 测试流程
- `TQ 数据架构说明.md` - 架构设计

---

**最后更新**: 2026-03-17
**版本**: v1.0
