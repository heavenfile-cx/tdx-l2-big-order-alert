# 问题记录

## 2026-03-30 配置热加载功能

**功能说明**：
消费业务修改 `ddyj_config.txt` 后，服务器自动检测并热加载配置。

**实现方案**：
1. 主循环中每轮检测配置文件修改时间 (`os.path.getmtime`)
2. 变更时自动调用 `load_config()` 重新解析
3. 配置变更后重置成交量追踪，避免计算错误

**配置格式**：
```
zxg                      # 自选股
储能                     # 储能概念板块
zxg and 储能             # 自选股与储能的交集
```

**变更记录**：
- `_load_stocks()` 新增支持 `ddyj_config.txt` 解析
- `_check_config_reload()` 检测配置文件变更
- `_reset_volumes()` 配置变更后重置状态

**状态**：✅ 已实现

---

## ⚠️ 重要：启动方式（必读）

**正确的启动命令**：
```powershell
& "C:\Users\Administrator\AppData\Local\Programs\Python\Python314\python.exe" "c:\Users\Administrator\Documents\trae_projects\L2 DLL\tdx_server_launcher.py"
```

**关键点**：
1. **必须使用绝对路径指定Python解释器**，否则PyManager会启动另一个Python进程
2. 代码中已修改为自动查找有效的TQ初始化文件
3. 不需要切换到通达信目录

**问题原因**：
- 当在通达信目录下运行 `python xxx.py` 时，PyManager会检测到并启动自己的Python进程来运行同一个脚本
- 两个Python进程同时尝试初始化TQ，导致冲突

**2026-03-25 验证**：
- ✅ 使用绝对路径启动成功
- ✅ TQ初始化成功，run_id: 4
- ✅ 只有一个Python进程运行

---

## 2026-03-26 TQ初始化问题修复

**问题描述**：
TQ初始化经常失败，返回 run_id < 0

**根本原因**：
1. `tdx_server_launcher.py` 使用 `tq_init.py` 作为初始化文件
2. 但 `tq_init.py` 只是一个注释文件（只有 `# TQ init marker`）
3. `start_tdx_server.py` 文件不存在
4. TQ初始化需要一个真实存在的策略文件路径

**解决方案**：
自动查找有效的初始化文件：
```python
init_files = [
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py",
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_launcher.py",
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor.py",
]
for f in init_files:
    if os.path.exists(f):
        tdx_init_path = f
        break
```

**修改文件**：
- ✅ `tdx_server_launcher.py` - TQ初始化路径
- ✅ `tdx_unified_server_with_consumer.py` - TQDataFetcher._connect()

**其他优化**：
- 移除冗余日志输出，减少I/O开销
- 修复 `_check_alerts` 方法字典访问问题
- 统一价格获取方法 `_get_price()`

**待同步**：
- ⚠️ 需要手动同步 `D:\new_tdx64\PYPlugins\user\tdx_server_launcher.py`

---

## 2026-03-26 共享内存并发安全改进

**问题描述**：
多个高频消费业务接入服务器时，存在并发安全问题

**发现的问题**：

| 问题 | 风险等级 | 说明 |
|------|----------|------|
| 双缓冲区切换非原子 | 严重 | 读写并发时可能读到不完整数据 |
| 无锁保护 | 严重 | 多消费者并发访问无互斥机制 |
| 本地缓存非线程安全 | 中等 | 多线程访问 `_local_cache` 无保护 |
| 哈希冲突风险 | 中等 | 不同股票可能哈希到同一槽位 |

**解决方案**：

1. **写锁保护**：服务器进程持有文件锁，写入时加锁
2. **原子性切换**：写入完成后验证数据完整性再切换缓冲区索引
3. **缓存锁**：对 `_local_cache` 操作加线程锁
4. **写入模式标记**：消费者无法写入，只能读取

**修改内容**：
```python
# 1. 写入模式标记
self._is_writer = create  # 服务器=True，消费者=False

# 2. 原子性写入验证
self.shm.seek(write_offset)
check_len_bytes = self.shm.read(4)
if len(check_len_bytes) >= 4:
    check_len = struct.unpack('I', check_len_bytes)[0]
    if check_len == len(data_bytes):  # 验证成功才切换
        self._set_active_buffer(code, inactive_buffer)

# 3. 缓存访问加锁
with self._cache_lock:
    self._local_cache[code] = result
```

**健康检测机制**：
```python
ConsumerAPI.check_data_freshness(codes, max_stale_seconds=10)
# 返回: {status, fresh_count, stale_count, consecutive_stale}
```

**待验证**：
- [ ] 明日开盘验证多消费者并发访问稳定性
- [ ] 验证数据延迟是否在毫秒级

---

### 2026-03-25 逐笔数据获取问题

**问题描述**:  
服务器无法获取逐笔数据（tick数据），共享内存中没有逐笔数据

**原因分析**:
1. TQ的 `get_market_data` 方法的 `valid_periods` 不包含 `'tick'`
2. TQ没有 `get_history_ticks` 方法
3. pytdx方案不可行，需要券商开通QMT资格才能获取L2数据

**尝试过的方案**:
- ❌ TQ `get_market_data(period='tick')` - 不支持tick周期
- ❌ TQ `get_history_ticks` - 方法不存在
- ❌ pytdx `get_transaction_data` - 需要QMT资格

**待探索方案**:
1. 读取通达信本地缓存文件（需要逆向工程）
2. 寻找其他数据源

**状态**: ⏳ 待解决

---

### 2026-03-25 ddyj_monitor_l2_full.py 分析

**发现**：
- `ddyj_monitor_l2_full.py` 使用 `tq.get_history_ticks()` 获取逐笔数据
- `data_collector.py` 也使用 `tq.get_history_ticks()` 获取逐笔数据
- **但TQ中不存在 `get_history_ticks` 方法！**

**结论**：
- 这些代码可能是从其他地方复制过来的，但当前TQ版本不支持
- 或者这个方法需要特定的配置才能工作
- 需要确认TQ是否有其他版本或配置支持逐笔数据

---

### 2026-03-25 服务器自动启动问题

**问题描述**：
今天交易时段服务器没有运行，导致 `snapshots.json` 数据是旧的（2026-03-23）

**原因分析**：
1. `tdx_server_launcher.py` 不在通达信策略配置中
2. 所有策略的 `AutoRun` 都是 `0`（不自动运行）
3. 通达信不会自动启动服务器

**解决思路**：

**方案一：单实例检测**
- 添加 `singleton.py` 检测是否已有进程运行
- 问题：如果通达信自动启动 + 手动启动，第二个进程会退出

**方案二：智能检测复用（已实现）**
- 如果TQ初始化失败，检测数据是否在变化
- 如果数据在变化，说明已有TQ在工作，复用现有连接
- 如果数据未变化，说明TQ未工作，初始化失败

**实现代码**：
```python
def _init_tq(self) -> bool:
    try:
        tq.initialize(init_path)
        if tq.run_id >= 0:
            # 正常初始化成功
            return True
        else:
            # 检测是否已有TQ在工作
            if self._check_existing_tq_working():
                # 复用现有连接
                return True
            return False
    except Exception as e:
        # 异常时也检测是否已有TQ在工作
        if self._check_existing_tq_working():
            return True
        return False

def _check_existing_tq_working(self) -> bool:
    # 检测 snapshots.json 时间戳是否在变化
    # 如果变化，说明TQ正常工作
```

**好处**：
- 不会冲突：通达信自动启动 + 手动启动都能正常工作
- 自动恢复：如果现有TQ异常，会检测到并尝试重新初始化
- 无需手动干预：可以设置 `AutoRun=1`

**已完成的操作**：
- ✅ 复制 `tdx_server_launcher.py` 到通达信目录
- ✅ 复制 `singleton.py` 到通达信目录
- ✅ 实现智能检测复用逻辑
- ✅ 添加非交易时段判断
- ✅ 测试通过
- ✅ 用户已在通达信中启动服务器

**待操作**：
- 在通达信中设置 `tdx_server_launcher.py` 为自动运行（`AutoRun=1`）

---

### 2026-03-25 共享内存写入功能实现

+ 
**修改内容**：
+ 1. `StockQuote` 数据类添加 `version` 字段
+ 2. `_save_snapshot` 方法添加写入共享内存逻辑
+ 3. 新增 `_save_snapshot_to_shm` 方法
+ 
**版本号机制**：
- 每次更新快照时 `version + 1`
- 客户端通过检测 `version` 变化来触发处理
+ 
**测试结果**：
- ✅ 导入成功
- ✅ `StockQuote` 包含 `version` 字段
- ✅ 备份完成: `backup_20260325_171636`
+ 
**待验证（明天交易时段）：
1. 服务器是否成功初始化共享内存
2. 快照数据是否正确写入共享内存
3. `version` 字段是否正确递增
4. 消费业务是否能正确读取共享内存数据
+ 
**备份位置**: `c:\Users\Administrator\Documents\trae_projects\L2 DLL\backup_20260325_171636\`

---

### 2026-03-25 DDYJ Monitor L2 启动方式

**问题**：
- `ddyj_monitor_l2_full.py` 也存在通达信自动启动重复进程的问题
- 和 `tdx_server_launcher.py` 一样，需要单实例检测

**解决方案**：
创建启动脚本 `ddyj_monitor_l2_launcher.py`：
```powershell
& "C:\Users\Administrator\AppData\Local\Programs\Python\Python314\python.exe" "c:\Users\Administrator\Documents\trae_projects\L2 DLL\ddyj_monitor_l2_launcher.py"
```

**关键点**：
1. 使用绝对路径指定Python解释器
2. 启动脚本中添加单实例检测
3. 不需要切换到通达信目录

---

### 2026-03-25 共享内存写入功能实现

**修改内容**：
1. `StockQuote` 数据类添加 `version` 字段
2. `_save_snapshot` 方法添加版本号递增逻辑
3. 新增 `_save_snapshot_to_shm` 方法写入共享内存

**数据流程**：
```
TQ快照 → _save_snapshot() → JSON文件 + 共享内存
                              ↓
                         version字段递增
```

**备份位置**: `backup_20260325_171636/`

---

## 当前状态

**更新时间**: 2026-03-26 13:25  
**整体进度**: 服务器运行成功，数据正常写入共享内存和JSON文件

---

## 今日工作总结 (2026-03-26)

### 问题诊断
1. TQ返回的数据类型是字典（`dict`），但代码中使用 `hasattr` 和 `getattr` 检查属性
2. `_get_attr` 方法只支持对象，不支持字典
3. 空JSON文件导致 `json.load()` 解析失败

### 解决方案

**问题1: TQ数据类型不匹配**
- TQ的 `get_market_snapshot()` 返回字典类型
- 代码中使用 `snapshot.get("last_price", 0)` 获取数据
- 但 `_get_attr` 方法使用 `getattr()` 导致失败

**修复代码**:
```python
def _get_attr(self, obj, name, default=0):
    if isinstance(obj, dict):
        val = obj.get(name, default)
    else:
        val = getattr(obj, name, default)
    return val if val else default
```

**问题2: 空JSON文件解析失败**
- `snapshots.json` 文件为空时，`json.load()` 抛出异常
- 导致后续数据无法写入

**修复代码**:
```python
data = {}
if os.path.exists(snapshot_file):
    try:
        with open(snapshot_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if content:
                data = json.loads(content)
    except:
        data = {}
```

### 已完成
- ✅ 修复 `_process_snapshot` 方法支持字典类型
- ✅ 修复 `_get_attr` 方法同时支持字典和对象
- ✅ 修复空JSON文件解析失败问题
- ✅ 添加详细的调试日志
- ✅ 服务器成功运行，数据正常写入

### 验证结果
```
共享内存数据: price=16.12, ver=13 ✅
JSON文件数据: version=13 ✅
```

### 服务器端优化 (2026-03-26 下午)

**问题：延迟过高（约1.7秒）**

**优化内容：**
1. **移除JSON文件写入** ✅
   - `_save_snapshot()` 不再写入 `snapshots.json`
   - 直接写入共享内存，减少I/O开销

2. **批次大小优化** ✅
   - `BATCH_SIZE` 从 50 改为 100
   - 120只股票只需2批处理（原来3批）

3. **轮询间隔优化** ✅
   - 主循环间隔从 0.1秒 改为 0.01秒
   - 每轮处理完所有批次后只等待 0.01秒

**理论延迟改进：**
```
原来：3批 × 0.1秒间隔 ≈ 1.5-2秒
现在：2批 × 0.01秒 ≈ 0.02秒
```

**待明日开盘验证：**
- 共享内存延迟应降至毫秒级
- 预警触发更及时

---

## 昨日工作总结 (2026-03-25)

### 问题诊断
1. 发现今天交易时段服务器没有运行
2. 声音: `test_init.py` 文件不存在导致TQ初始化失败
3. 原因： `tdx_server_launcher.py` 不在通达信策略配置中， 且 `AutoRun=0`（不自动运行）

4. 多个Python进程同时运行 `tdx_server_launcher.py`， 导致竞争

### 解决方案
实现了**智能检测复用**机制：

```
启动服务器
    ↓
尝试初始化TQ
    ↓
┌─────────────────────────────────────┐
│  run_id >= 0?                               │
│  ├─ 是 → 正常初始化成功              │
│  └─ 否 → 检测是否交易时段            │
│           ├─ 否 → 复用模式成功       │
│           └─ 是 → 检测数据变化       │
│                ├─ 变化 → 复用成功    │
│                └─ 不变 → 初始化失败  │
└─────────────────────────────────────┘
```

### 已完成
- ✅ 实现智能检测复用逻辑
- ✅ 添加非交易时段判断
- ✅ 复制文件到通达信目录
- ✅ 测试通过
- ✅ 用户已在通达信中启动服务器

---

## 关键问题

### 1. TQ初始化问题 (已解决)

**问题描述**:  
TQ接口初始化失败，返回"返回ID小于0"

**原因分析**:
- TQ接口需要从通达信插件目录运行
- 初始化路径必须符合TQ的格式要求
- 之前的Python进程可能占用TQ连接

**解决方案**:
- ✅ 切换工作目录到 `D:\new_tdx64\PYPlugins\user`
- ✅ 使用通达信目录下的文件路径初始化
- ✅ 确保没有残留的Python进程

**启动命令**:
```powershell
Set-Location D:\new_tdx64\PYPlugins\user; python "c:\Users\Administrator\Documents\trae_projects\L2 DLL\tdx_server_launcher.py"
```

**状态**: ✅ 已解决

---

### 2. tqcenter 崩溃问题

**问题描述**:  
原单一程序 `ddyj_monitor_l2_full.py` 在运行过程中 tqcenter 会崩溃

**原因分析**:
- 多线程并发调用 TQ 接口
- 连接数过多导致资源耗尽
- 没有连接复用机制

**解决方案**:
- ✅ 创建连接池模块 `tq_connection_pool.py`
- ✅ 限制最大连接数为3
- ✅ 分批串行拉取数据 (每批50股)

**状态**: ✅ 已验证

---

### 3. 服务器与消费者通信

**问题描述**:  
需要服务器和消费者进程间共享数据

**解决方案**:
- ✅ 使用文件共享存储 (JSON文件)
- ✅ 定义标准数据协议 `shared_protocol.py`
- ✅ 预警信号通过 alerts.json 传递

**状态**: ✅ 已实现

---

## 测试记录

### 2026-03-24 11:08 实盘测试结果

| 项目 | 状态 | 说明 |
|------|------|------|
| 服务器启动 | ✅ 成功 | 从通达信目录启动 |
| TQ初始化 | ✅ 成功 | run_id: 4 |
| 配置加载 | ✅ 成功 | buy>=5000000, sell>=5000000 |
| 股票池加载 | ✅ 成功 | 自选股81只 |
| 板块数据保存 | ✅ 成功 | 11个板块 |
| 快照数据获取 | ✅ 成功 | 1944条快照 |
| 数据格式验证 | ✅ 成功 | JSON格式正确 |

**关键发现**:
1. TQ接口必须从通达信插件目录运行
2. 初始化路径需要是通达信目录下的文件路径
3. 工作目录切换到 `D:\new_tdx64\PYPlugins\user` 后TQ初始化成功

---

## 已解决问题

| 问题 | 解决方案 | 完成日期 |
|------|----------|----------|
| TQ初始化失败 | 从通达信目录运行服务器 | 2026-03-24 |
| 连接池管理 | 创建 TQConnectionPool 单例类 | 2026-03-23 |
| 数据协议定义 | 创建 shared_protocol.py | 2026-03-23 |
| 分批拉取机制 | 在 tdx_data_server.py 中实现 | 2026-03-23 |

---

## 下一步计划

1. **立即**: 下午开盘后验证价格修复
2. **短期**: 消费业务接入测试
3. **中期**: 优化性能
4. **长期**: 增加更多消费业务

---

## Bug修复记录

### 2026-03-24 价格字段名问题

**问题描述**:  
预警价格与实际价格不符

**原因分析**:
- TQ快照数据字段名是大写的（`Now`, `Volume`, `Open` 等）
- 服务器代码使用的是小写的字段名（`now`, `volume`, `open`）
- 导致获取到的是默认值0或错误值

**解决方案**:
- ✅ 修改 `_process_snapshot` 方法使用正确的字段名
- ✅ 修改 `_check_alerts` 方法使用正确的字段名
- ✅ 修改 `_save_snapshot` 方法使用正确的字段名
- ✅ 修改 `_save_alert` 方法使用正确的字段名

**TQ快照数据字段对照表**:
| 服务器字段 | TQ字段 | 说明 |
|-----------|--------|------|
| price | Now | 当前价 |
| open | Open | 开盘价 |
| high | Max | 最高价 |
| low | Min | 最低价 |
| volume | Volume | 成交量 |
| amount | Amount | 成交额 |
| last_close | LastClose | 昨收 |
| avg_price | Average | 均价 |
| bid_price1 | Buyp[0] | 买一价 |
| ask_price1 | Sellp[0] | 卖一价 |

**状态**: ✅ 已修复，待下午开盘验证

---

### 2026-03-24 逐笔数据写入共享内存

**问题描述**:  
消费业务读取的是共享内存中的逐笔数据，但服务器只写入JSON文件，没有写入共享内存

**解决方案**:
- ✅ 服务器添加 `SharedMemoryBuffer` 初始化
- ✅ 服务器添加 `_save_ticks_to_shm` 方法
- ✅ 逐笔数据同时写入JSON文件和共享内存

**代码修改**:
```python
# 导入
from tdx_unified_server_with_consumer import SharedMemoryBuffer, TickData

# 初始化共享内存
self.shm_buffer = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=True)

# 写入共享内存
def _save_ticks_to_shm(self, code: str, ticks: list) -> None:
    tick_objects = []
    for t in ticks:
        tick = TickData(
            code=code,
            price=float(t.get('price', 0)),
            volume=int(t.get('volume', 0)),
            turnover=float(t.get('turnover', 0)),
            direction=int(t.get('direction', 0)),
            time=t.get('time', ''),
        )
        tick_objects.append(tick)
    
    if tick_objects:
        self.shm_buffer.write_ticks(code, tick_objects)
```

**状态**: ✅ 已修复，待明日开盘验证

---

### 2026-03-24 自动启动功能

**功能描述**:  
服务器在交易时段自动启动运行

**实现方式**:
- 守护进程模式运行
- 检测交易时段（9:15-15:05）
- 非交易时段自动等待
- TQ初始化失败自动重试（指数退避，最大60秒）
- 午休时段继续等待下午开盘

**启动命令**:
```powershell
Set-Location D:\new_tdx64\PYPlugins\user; python "c:\Users\Administrator\Documents\trae_projects\L2 DLL\tdx_server_launcher.py"
```

**特性**:
- ✅ 交易时段自动启动
- ✅ 非交易时段自动等待
- ✅ TQ初始化失败自动重试
- ✅ 午休时段继续等待
- ✅ 周末休市检测

---

## 功能点变更记录

### 2026-03-24

#### 新增功能

| 功能 | 文件 | 说明 |
|------|------|------|
| 服务器启动器 | tdx_server_launcher.py | 从通达信目录运行的服务器 |
| TQ初始化测试 | test_tq_from_tdx_dir.py | 测试TQ初始化 |

#### 设计决策

1. **为什么从通达信目录运行?**
   - TQ接口需要通达信环境
   - 初始化路径必须是通达信目录下的文件
   - 工作目录影响TQ的内部状态

2. **为什么使用文件共享存储?**
   - 简单易用，无需额外依赖
   - 支持跨进程共享
   - 适合预警信号这种低频数据

3. **为什么限制连接数为3?**
   - TQ连接资源有限
   - 过多连接会导致崩溃
   - 串行分批拉取更稳定
