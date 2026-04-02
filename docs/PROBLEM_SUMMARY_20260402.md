# 问题总结：2026-04-02 共享内存修复

## 问题
Python `hash()` 函数使用随机种子，导致共享内存读写数据错乱

## 根因
Python 3.3+ 的 hash() 使用随机种子（PYTHONHASHSEED），导致：
- 同一代码在不同进程/运行时计算出不同的 hash 值
- 写入和读取使用不同的 hash 位置，造成数据错乱
- 读取到错误位置的数据

## 修复方案

### 1. CRC32 替代 hash()

**文件**: `tdx_unified_server_with_consumer.py`

**修改位置**:
- `_get_stock_base_offset()` - 第196行
- `_get_buffer_index_offset()` - 第204行
- `_get_ticks_base_offset()` - 第208行

**修改内容**:
```python
# 之前（错误）
code_hash = sum(ord(c) * (i + 1) for i, c in enumerate(code)) % self.MAX_STOCKS

# 之后（正确）
code_hash = zlib.crc32(code.encode()) % self.MAX_STOCKS
```

### 2. 股票名称缓存获取

**文件**: `tdx_server_launcher.py`

**新增内容**:
```python
# 第95行 - 添加缓存字典
self._stock_name_cache = {}

# 第639-660行 - 新增方法
def _get_stock_name_with_cache(self, code: str) -> str:
    if code in self._stock_name_cache:
        return self._stock_name_cache[code]

    name_from_block = self.block_loader.get_stock_name(code)
    if name_from_block and not name_from_block.startswith("股票"):
        self._stock_name_cache[code] = name_from_block
        return name_from_block

    if self.tq:
        try:
            info = self.tq.get_stock_info(code)
            if info:
                name = info.get('Name') or info.get('name') or info.get('stock_name', '')
                if name:
                    self._stock_name_cache[code] = name
                    return name
        except Exception as e:
            logger.debug(f"获取股票名称失败 {code}: {e}")

    self._stock_name_cache[code] = name_from_block
    return name_from_block

# 第671行 - 使用新方法
name=self._get_stock_name_with_cache(code),
```

### 3. hash 碰撞检测

**文件**: `tdx_unified_server_with_consumer.py`

**修改位置**: `read_quote()` 方法

**新增逻辑**:
```python
if d.get('code') != code:
    logger.warning(f"共享内存hash碰撞: 请求 {code}, 读取 {d.get('code')}, offset={read_offset}")
    return None
```

### 4. close() bug 修复

**文件**: `tdx_unified_server_with_consumer.py`

**问题**: 当 `create=False`（reader模式）时，`_write_lock_file` 属性不存在，导致 close() 报错

**修复**:
```python
def close(self):
    if self.shm:
        self.shm.close()
        self.shm = None
    if self._is_writer and hasattr(self, '_write_lock_fd') and self._write_lock_fd is not None:
        try:
            os.close(self._write_lock_fd)
        except:
            pass
    if hasattr(self, '_write_lock_file') and os.path.exists(self._write_lock_file):
        try:
            os.unlink(self._write_lock_file)
        except:
            pass
```

### 5. BUFFER_INDEX_COUNT 扩大

**文件**: `tdx_unified_server_with_consumer.py`

**修改**: 从 512 扩大到 4096，减少碰撞概率

## 验证结果

### 非交易时段验证（2026-04-02 15:04）

| 验证项 | 结果 |
|--------|------|
| 股票数据 | 55 只 ✓ |
| 正常名称 | 55 只 (100%) ✓ |
| 空名称 | 0 只 ✓ |
| 默认名称(股票xxxxx) | 0 只 ✓ |
| read_quote 正常 | 10/10 ✓ |
| 数据错乱 | 0 ✓ |
| close() | 成功 ✓ |

### 待明天开盘验证

- [ ] 客户端预警显示中文名称
- [ ] TQ 数据异常时监控系统是否正常触发

## 经验教训

### 1. 不要依赖 Python 内置 hash()
Python 的 hash() 不是确定性的，不能用于跨进程/跨运行的场景

### 2. 始终验证写入
共享内存写入后应该验证读取的数据是否匹配

### 3. 非交易时段可直接验证
不需要 TQ 连接，可以通过读取共享内存验证数据正确性