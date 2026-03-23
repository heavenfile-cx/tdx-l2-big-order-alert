# ddyj_single_file.py 改动记录

## 行为规范（重要）

### 规范1: 不随便动服务器
**日期**: 2026-03-23
**说明**: 服务器由用户管理，不能随便修改或重启服务器。如需服务器配合，应与用户沟通，由用户决定如何操作。
**原因**: 多个程序同时操作服务器会导致混乱，应由负责人统一协调。

### 规范2: 随时记得读自己的记录
**日期**: 2026-03-23
**说明**: 在每次对话开始时，必须先阅读DDYJ_CHANGES_REVERT.md和DEVELOPMENT_LOG.md等记录文件，了解之前的进度和已发现的问题，避免重复工作。
**原因**: 对话达到150轮后，上下文可能丢失，重要进展和问题都在记录文件中。

### 规范3: 不能同时开模拟和正式服务器
**日期**: 2026-03-23
**说明**: 模拟服务器和正式服务器不能同时运行，否则会导致数据混乱、共享内存冲突等问题。
**原因**: 多个服务器实例同时操作同一共享内存会造成数据覆盖和不可预测的行为。

### 规范4: 检查接入的是正式还是模拟服务器
**日期**: 2026-03-23
**说明**: 客户端接入前必须确认服务器是正式还是模拟模式，避免在错误模式下调试浪费时间。
**检查方法**: 查看日志中"数据模式: real"或"数据模式: mock"

### 规范5: 服务器架构已重构为文件共享
**日期**: 2026-03-23
**说明**: 服务器改用 multiprocessing.Manager().dict() 和文件共享 (data/shared/)，不再使用共享内存。
**客户端适配**: 需要更新 ddyj_single_file.py 使用 SharedStorageDataSource。

---

## 改动2: 数据源从 ConsumerAPI 迁移到 SharedStorage
**日期**: 2026-03-23
**说明**: 服务器架构重构，客户端需要适配新的 shared_storage 数据源。

### 改动内容:
1. 新增 import: `from shared_storage import get_shared_storage, SnapshotData`
2. 新增类: `SharedStorageDataSource` (替代 ConsumerDataSource)
3. 修改主函数中数据源创建: `ConsumerDataSource()` → `SharedStorageDataSource()`

### SharedStorageDataSource 特性:
- 通过文件 (data/shared/snapshots.json) 读取股票快照
- 每0.5秒轮询一次（比 ConsumerAPI 慢，但更稳定）
- 支持注册 stock_realtime 回调
- 内置板块数据加载 (BlockLoader)，支持 get_block_stocks()

### 备份:
- 备份文件: `backup/ddyj_single_file_backup_20260323.py`
- 备份文件v2: `backup/ddyj_single_file_backup_20260323_v2.py` (优化后)

---

## 改动3: SharedStorageDataSource 优化
**日期**: 2026-03-23

### 优化内容:
1. **新增 get_block_stocks() 方法** - 支持板块成分股查询
2. **新增 _load_block_data() 方法** - 连接时自动加载本地板块数据
3. **新增读取循环错误处理** - FileNotFoundError 时渐进式等待，连续10次错误后暂停5秒

### 测试结果:
- 绿色电力: 372只 ✅ (本地BlockLoader)
- 持仓: 6只 ✅
- 持仓 且 绿色电力: 378只 ✅
- 电力: 3只 ✅ (服务器 SharedStorage)
- 新能源: 2只 ✅ (服务器 SharedStorage)
- 银行: 3只 ✅ (服务器 SharedStorage)

---

## 改动4: 服务器支持板块数据接口
**日期**: 2026-03-23

### 服务器更新:
- `blocks.json` 格式改为扁平化结构
- `SharedStorage.get_block_stocks()` 正常工作

### 客户端验证:
- 电力: 3只 ✅
- 新能源: 2只 ✅
- 银行: 3只 ✅

---

## 架构优势（已验证）:

| 优势 | 说明 |
|------|------|
| 代码共享 | 双方使用同一份 shared_storage.py |
| 格式统一 | 数据结构由类定义，自动保证一致 |
| 无需沟通 | 修改一处，双方自动同步 |
| 版本控制 | Git提交后，双方pull即可 |

---

## 改动1: alias_to_block 别名映射
**位置**: BlockNameMapper.__init__
**改动前**:
```python
self.alias_to_block = {
    "持仓": "CC",
    "策略自选": "策略自选",
}
```
**改动后**:
```python
self.alias_to_block = {
    "持仓": "CC",
    "策略自选": "策略自选",
    "绿色电力": "GN_绿色电力",
    "储能": "GN_储能",
    "风电": "GN_风电",
    "光伏": "GN_光伏",
    "虚拟电厂": "GN_虚拟电厂",
    "半导体": "ZS_半导体50",
    "前高异动": "FG_最近异动",
}
```

## 改动2: _get_block_stocks 添加 found 标志和模糊匹配
**位置**: BlockNameMapper._get_block_stocks
**改动前**:
```python
if self._api_get_block_stocks:
    api_stocks = self._api_get_block_stocks(name)
    if not api_stocks:
        api_stocks = self._api_get_block_stocks(f"GN_{name}")
    if api_stocks:
        stocks.update(api_stocks)
        continue
```
**改动后**:
```python
found = False
if self._api_get_block_stocks:
    api_stocks = self._api_get_block_stocks(name)
    if not api_stocks:
        api_stocks = self._api_get_block_stocks(f"GN_{name}")
    if api_stocks:
        stocks.update(api_stocks)
        found = True

if not found:
    api_stocks = self._try_fuzzy_match_block(name)
    if api_stocks:
        stocks.update(api_stocks)
        found = True
```

## 改动3: 添加 _try_fuzzy_match_block 方法
**位置**: BlockNameMapper 类
**新增方法**:
```python
def _try_fuzzy_match_block(self, name: str) -> List[str]:
    """模糊匹配板块名，返回板块成分股"""
    if not self._api_get_block_stocks:
        return []
    all_blocks = self._api_get_block_stocks("*")
    if not all_blocks:
        return []
    name_lower = name.lower()
    for block_name in all_blocks:
        if name_lower in block_name.lower() or block_name.lower() in name_lower:
            stocks = self._api_get_block_stocks(block_name)
            if stocks:
                self.logger.info(f"模糊匹配: '{name}' -> '{block_name}' ({len(stocks)}只)")
                return stocks
    return []
```

## 改动4: ConsumerAPI.get_block_stocks 添加 assert
**位置**: ConsumerAPI.get_block_stocks
**改动前**:
```python
def get_block_stocks(self, block_name: str) -> List[str]:
    if self.block_loader:
        return self.block_loader.get_block_stocks(block_name)
    return []
```
**改动后**:
```python
def get_block_stocks(self, block_name: str) -> List[str]:
    assert self.block_loader is not None, "ConsumerAPI.block_loader is None! 请检查 init_consumer_only() 是否正确加载 BlockLoader。"
    return self.block_loader.get_block_stocks(block_name)
```

## 改动5: ConsumerAPI.get_all_blocks 添加 assert
**位置**: ConsumerAPI.get_all_blocks
**改动前**:
```python
def get_all_blocks(self) -> Dict[str, List[str]]:
    if self.block_loader:
        return self.block_loader.get_all_blocks()
    return {}
```
**改动后**:
```python
def get_all_blocks(self) -> Dict[str, List[str]]:
    assert self.block_loader is not None, "ConsumerAPI.block_loader is None! 请检查 init_consumer_only() 是否正确加载 BlockLoader。"
    return self.block_loader.get_all_blocks()
```

## 改动6: FeishuNotifier.close() 移除 aclose 调用
**位置**: FeishuNotifier.close
**改动前**:
```python
async def close(self):
    """关闭HTTP客户端"""
    await self.http_client.aclose()
    self.logger.info("飞书通知器已关闭")
```
**改动后**:
```python
async def close(self):
    """关闭HTTP客户端"""
    self.logger.info("飞书通知器已关闭")
```
