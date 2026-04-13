#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通达信统一数据服务器 - 集成消费业务版本

核心特性：
1. 真实数据模式：TQ实时行情 → 写入共享内存 (交易时段)
2. 模拟数据模式：生成模拟数据 → 写入共享内存 (非交易时段)
3. ConsumerAPI：消费业务从共享内存读取数据
4. 支持多消费者并发访问
5. 高频数据采集 (0.1秒间隔)

消费业务使用示例：
    from tdx_unified_server_with_consumer import ConsumerAPI, get_consumer_api

    api = get_consumer_api()
    quote = api.get_stock_quote("000001.SZ")
"""

import os
import sys
import json
import time
import struct
import random
import threading
import logging
import mmap
import signal
import zlib
from datetime import datetime, time as dt_time
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, field
from collections import deque

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("tdx_server_consumer.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TDXServer")

PYTDX_PATHS = [
    r"D:\new_tdx64\PYPlugins",
    r"D:\new_tdx64\PYPlugins\user",
    r"D:\new_tdx64\PYPlugins\sys",
]
for p in PYTDX_PATHS:
    if p not in sys.path:
        sys.path.insert(0, p)

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
if PROJECT_PATH not in sys.path:
    sys.path.insert(0, PROJECT_PATH)


class DataMode(Enum):
    REAL = "real"
    MOCK = "mock"


TRADING_START = dt_time(9, 15)
TRADING_END = dt_time(15, 5)


def is_trading_time() -> bool:
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    current_time = now.time()
    return TRADING_START <= current_time <= TRADING_END


@dataclass
class StockQuote:
    code: str
    name: str = ""
    last_price: float = 0.0
    open: float = 0.0
    high: float = 0.0
    low: float = 0.0
    close: float = 0.0
    volume: int = 0
    amount: float = 0.0
    bid_price1: float = 0.0
    bid_volume1: int = 0
    ask_price1: float = 0.0
    ask_volume1: int = 0
    timestamp: str = ""
    source: str = "unknown"
    blocks: List[str] = field(default_factory=list)
    version: int = 0

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "last_price": self.last_price,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "amount": self.amount,
            "bid_price1": self.bid_price1,
            "bid_volume1": self.bid_volume1,
            "ask_price1": self.ask_price1,
            "ask_volume1": self.ask_volume1,
            "timestamp": self.timestamp,
            "source": self.source,
            "blocks": self.blocks,
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "StockQuote":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in d.items() if k in valid_fields})


@dataclass
class TickData:
    code: str
    price: float
    volume: int
    turnover: float
    direction: int
    time: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "price": self.price,
            "volume": self.volume,
            "turnover": self.turnover,
            "direction": self.direction,
            "time": self.time,
        }


class SharedMemoryBuffer:
    HEADER_SIZE = 4096
    MAX_STOCKS = 2048
    MAX_TICKS = 200
    BUFFER_DATA_SIZE = 32 * 1024
    ENTRY_SIZE_PER_BUFFER = 4 + BUFFER_DATA_SIZE
    BUFFER_INDEX_SIZE = 16
    BUFFER_INDEX_COUNT = 2048
    LOCK_SIZE = 64
    PAGE_READWRITE = 0x04
    FILE_MAP_ALL_ACCESS = 0xF001F

    def __init__(self, name: str = "tdx_l2_shared_mem", create: bool = False):
        self.name = name
        self.size = 150 * 1024 * 1024
        self.shm = None
        self.handle = None
        self.view = None
        self._current_pos = 0
        self._is_writer = create
        self.entry_size = self.ENTRY_SIZE_PER_BUFFER * 2
        self.index_region_size = self.BUFFER_INDEX_COUNT * self.BUFFER_INDEX_SIZE
        self.stocks_region_size = self.MAX_STOCKS * self.entry_size
        self.ticks_entry_size = 4 + self.BUFFER_DATA_SIZE
        self.ticks_region_size = self.MAX_TICKS * self.ticks_entry_size
        self.data_region_offset = self.index_region_size
        self.ticks_region_offset = self.index_region_size + self.stocks_region_size
        self._init_windows_shm(create)
        self._local_cache = {}
        self._cache_lock = threading.Lock()
        if create:
            self._write_lock_file = os.path.join(os.path.expanduser("~"), f"{self.name}_write.lock")
            try:
                self._write_lock_fd = os.open(self._write_lock_file, os.O_RDWR | os.O_CREAT, 0o666)
                if hasattr(os, 'lockf'):
                    os.lockf(self._write_lock_fd, os.F_TLOCK, 1)
                    logger.info(f"获取写锁: {self._write_lock_file}")
                else:
                    logger.info(f"Windows平台，跳过文件锁")
            except Exception as e:
                logger.warning(f"写锁获取失败（可忽略）: {e}")
                self._write_lock_fd = None
        else:
            self._write_lock_fd = None

    def _init_windows_shm(self, create: bool = False):
        import ctypes
        kernel32 = ctypes.windll.kernel32

        CreateFileMappingW = kernel32.CreateFileMappingW
        CreateFileMappingW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_wchar_p]
        CreateFileMappingW.restype = ctypes.c_void_p

        OpenFileMappingW = kernel32.OpenFileMappingW
        OpenFileMappingW.argtypes = [ctypes.c_ulong, ctypes.c_bool, ctypes.c_wchar_p]
        OpenFileMappingW.restype = ctypes.c_void_p

        MapViewOfFile = kernel32.MapViewOfFile
        MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_size_t]
        MapViewOfFile.restype = ctypes.c_void_p

        self._MapViewOfFile = MapViewOfFile
        self._CreateFileMappingW = CreateFileMappingW
        self._OpenFileMappingW = OpenFileMappingW

        shm_name = f"Global\\{self.name}"

        try:
            if create:
                self.handle = CreateFileMappingW(-1, None, self.PAGE_READWRITE, 0, self.size, shm_name)
                if not self.handle:
                    raise Exception("CreateFileMappingW failed")
                logger.info(f"共享内存创建: {shm_name}, 大小: {self.size // 1024 // 1024}MB")
            else:
                self.handle = OpenFileMappingW(self.FILE_MAP_ALL_ACCESS, False, shm_name)
                if not self.handle:
                    raise Exception("OpenFileMappingW failed")
                logger.info(f"共享内存连接: {shm_name}, 大小: {self.size // 1024 // 1024}MB")

            self.view = MapViewOfFile(self.handle, self.FILE_MAP_ALL_ACCESS, 0, 0, self.size)
            if not self.view:
                raise Exception("MapViewOfFile failed")

            self.shm = self

        except Exception as e:
            logger.error(f"共享内存初始化失败: {e}")
            raise

    def seek(self, offset: int, whence: int = 0) -> int:
        if whence == 0:
            self._current_pos = offset
        elif whence == 1:
            self._current_pos += offset
        elif whence == 2:
            self._current_pos = self.size + offset
        return self._current_pos

    def read(self, length: int) -> bytes:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        buf = ctypes.create_string_buffer(length)
        ctypes.memmove(buf, self.view + self._current_pos, length)
        self._current_pos += length
        return buf.raw

    def write(self, data: bytes) -> int:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        ctypes.memmove(self.view + self._current_pos, data, len(data))
        self._current_pos += len(data)
        return len(data)

    def _find_slot(self, code: str, for_write: bool = False) -> int:
        code_hash = zlib.crc32(code.encode()) % self.BUFFER_INDEX_COUNT
        first_empty = -1
        code_bytes = code.encode('utf-8')[:10].ljust(10, b'\x00')
        for i in range(self.BUFFER_INDEX_COUNT):
            slot = (code_hash + i) % self.BUFFER_INDEX_COUNT
            offset = slot * self.BUFFER_INDEX_SIZE
            self.shm.seek(offset)
            data = self.shm.read(self.BUFFER_INDEX_SIZE)
            if len(data) < 12:
                if first_empty < 0:
                    first_empty = slot
                if for_write:
                    return slot
                return first_empty
            stored_code = data[:10].rstrip(b'\x00').decode('utf-8', errors='ignore')
            if stored_code == code:
                return slot
            if not stored_code and first_empty < 0:
                first_empty = slot
        return first_empty if first_empty >= 0 else code_hash

    def _get_stock_base_offset(self, code: str) -> int:
        slot = self._find_slot(code, for_write=False)
        return self.data_region_offset + slot * self.entry_size

    def _get_buffer_offset(self, code: str, buffer_idx: int) -> int:
        base = self._get_stock_base_offset(code)
        return base + buffer_idx * self.ENTRY_SIZE_PER_BUFFER

    def _get_buffer_index_offset(self, code: str) -> int:
        slot = self._find_slot(code, for_write=False)
        return slot * self.BUFFER_INDEX_SIZE

    def _get_ticks_base_offset(self, code: str) -> int:
        code_hash = zlib.crc32(code.encode()) % self.MAX_TICKS
        return self.ticks_region_offset + code_hash * self.ticks_entry_size

    def _get_active_buffer(self, code: str) -> int:
        try:
            index_offset = self._get_buffer_index_offset(code)
            self.shm.seek(index_offset + 10)
            data = self.shm.read(4)
            if len(data) < 4:
                return 0
            return struct.unpack('I', data)[0] & 1
        except:
            return 0

    def _set_active_buffer(self, code: str, buffer_idx: int) -> int:
        try:
            slot = self._find_slot(code, for_write=True)
            index_offset = slot * self.BUFFER_INDEX_SIZE
            self.shm.seek(index_offset)
            self.shm.write(code.encode('utf-8')[:10].ljust(10, b'\x00'))
            self.shm.write(struct.pack('I', buffer_idx))
            return buffer_idx
        except:
            return buffer_idx

    def _switch_buffer(self, code: str) -> int:
        slot = self._find_slot(code, for_write=True)
        index_offset = slot * self.BUFFER_INDEX_SIZE
        self.shm.seek(index_offset)
        self.shm.write(code.encode('utf-8')[:10].ljust(10, b'\x00'))
        self.shm.seek(index_offset + 10)
        data = self.shm.read(4)
        current = struct.unpack('I', data)[0] & 1 if len(data) == 4 else 0
        new_buffer = 1 - current
        self.shm.seek(index_offset + 10)
        self.shm.write(struct.pack('I', new_buffer))
        return new_buffer

    def write_quote(self, quote: StockQuote) -> bool:
        if not self._is_writer:
            logger.warning("非写入进程，无法写入共享内存")
            return False
        try:
            code = quote.code
            slot = self._find_slot(code, for_write=True)
            index_offset = slot * self.BUFFER_INDEX_SIZE
            self.shm.seek(index_offset)
            self.shm.write(code.encode('utf-8')[:10].ljust(10, b'\x00'))
            self.shm.seek(index_offset + 10)
            data = self.shm.read(4)
            current = struct.unpack('I', data)[0] & 1 if len(data) == 4 else 0
            inactive_buffer = 1 - current
            self.shm.seek(index_offset + 10)
            self.shm.write(struct.pack('I', inactive_buffer))

            write_offset = self.data_region_offset + slot * self.entry_size + inactive_buffer * self.ENTRY_SIZE_PER_BUFFER

            data = json.dumps(quote.to_dict(), ensure_ascii=False)
            data_bytes = data.encode('utf-8')

            self.shm.seek(write_offset)
            padding = self.BUFFER_DATA_SIZE - len(data_bytes)
            self.shm.write(struct.pack('I', len(data_bytes)))
            self.shm.write(data_bytes)
            self.shm.write(b'\x00' * padding)

            self.shm.seek(write_offset)
            check_len_bytes = self.shm.read(4)
            if len(check_len_bytes) >= 4:
                check_len = struct.unpack('I', check_len_bytes)[0]
                if check_len == len(data_bytes):
                    check_data = self.shm.read(check_len)
                    try:
                        check_quote = json.loads(check_data.decode('utf-8'))
                        if check_quote.get('code') != code:
                            logger.error(f"共享内存写入验证失败: 请求 {code}, 实际 {check_quote.get('code')}")
                            return False
                    except Exception as e:
                        logger.error(f"共享内存读取验证异常 {code}: {e}")
                        return False
                    self._set_active_buffer(code, inactive_buffer)

            with self._cache_lock:
                if code in self._local_cache:
                    del self._local_cache[code]

            return True
        except Exception as e:
            logger.error(f"写入行情失败 {quote.code}: {e}")
            return False

    def read_quote(self, code: str) -> Optional[StockQuote]:
        with self._cache_lock:
            cached = self._local_cache.get(code)
        try:
            active_buffer = self._get_active_buffer(code)
            read_offset = self._get_buffer_offset(code, active_buffer)

            self.shm.seek(read_offset)
            len_bytes = self.shm.read(4)
            if len(len_bytes) < 4:
                return cached

            data_len = struct.unpack('I', len_bytes)[0]
            if data_len == 0 or data_len > self.BUFFER_DATA_SIZE:
                return cached

            data_bytes = self.shm.read(data_len)
            data = data_bytes.decode('utf-8').rstrip('\0')
            d = json.loads(data)

            if d.get('code') != code:
                logger.warning(f"共享内存hash碰撞: 请求 {code}, 读取 {d.get('code')}, offset={read_offset}")
                return None

            result = StockQuote.from_dict(d)
            with self._cache_lock:
                self._local_cache[code] = result
            return result
        except Exception as e:
            logger.debug(f"读取行情失败 {code}: {e}")
            return cached

    def read_quote_raw(self, code: str) -> Optional[StockQuote]:
        try:
            active_buffer = self._get_active_buffer(code)
            read_offset = self._get_buffer_offset(code, active_buffer)

            self.shm.seek(read_offset)
            len_bytes = self.shm.read(4)
            if len(len_bytes) < 4:
                return None

            data_len = struct.unpack('I', len_bytes)[0]
            if data_len == 0 or data_len > self.BUFFER_DATA_SIZE:
                return None

            data_bytes = self.shm.read(data_len)
            data = data_bytes.decode('utf-8').rstrip('\0')
            d = json.loads(data)

            if d.get('code') != code:
                logger.warning(f"共享内存hash碰撞: 请求 {code}, 读取 {d.get('code')}, offset={read_offset}")
                return None

            return StockQuote.from_dict(d)
        except Exception as e:
            logger.debug(f"读取行情失败 {code}: {e}")
            return None

    def write_ticks(self, code: str, ticks: List[TickData]) -> bool:
        try:
            base = self._get_ticks_base_offset(code)
            ticks_data = json.dumps([t.to_dict() for t in ticks[-100:]], ensure_ascii=False)
            ticks_bytes = ticks_data.encode('utf-8')

            self.shm.seek(base)
            self.shm.write(struct.pack('I', len(ticks_bytes)))
            self.shm.write(ticks_bytes.ljust(self.BUFFER_DATA_SIZE, b'\0'))
            return True
        except Exception as e:
            logger.error(f"写入逐笔失败 {code}: {e}")
            return False

    def read_ticks(self, code: str, count: int = 100) -> List[TickData]:
        try:
            base = self._get_ticks_base_offset(code)
            self.shm.seek(base)
            len_bytes = self.shm.read(4)
            if len(len_bytes) < 4:
                return []

            data_len = struct.unpack('I', len_bytes)[0]
            if data_len == 0 or data_len > self.BUFFER_DATA_SIZE:
                return []

            data_bytes = self.shm.read(data_len)
            data = data_bytes.decode('utf-8').rstrip('\0')
            ticks_list = json.loads(data)
            return [TickData(**t) for t in ticks_list[-count:]]
        except Exception as e:
            logger.debug(f"读取逐笔失败 {code}: {e}")
            return []

    def close(self):
        if self.view:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.UnmapViewOfFile(ctypes.c_void_p(self.view))
            self.view = None
        if self.handle:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.CloseHandle(ctypes.c_void_p(self.handle))
            self.handle = None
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


class BlockLoader:
    def __init__(self, tdx_dir: str = r"D:\new_tdx64\T0002"):
        self.tdx_dir = tdx_dir
        self.hq_cache_dir = os.path.join(tdx_dir, "hq_cache")
        self.block_dir = os.path.join(tdx_dir, "blocknew")
        self._stock_to_blocks: Dict[str, List[str]] = {}
        self._block_to_stocks: Dict[str, List[str]] = {}
        self._stock_names: Dict[str, str] = {}
        self._loaded = False

    def load(self) -> bool:
        if self._loaded:
            return True
        try:
            self._load_stock_names()
            self._load_infoharbor_block()
            self._load_block_gn()
            self._load_custom_blocks()
            self._loaded = True
            logger.info(f"板块数据加载完成: {len(self._stock_to_blocks)} 只股票")
            return True
        except Exception as e:
            logger.error(f"板块数据加载失败: {e}")
            return False

    def _load_stock_names(self):
        """从 code2name.ini 加载股票名称"""
        code2name_file = os.path.join(self.hq_cache_dir, "code2name.ini")
        if not os.path.exists(code2name_file):
            logger.warning(f"code2name.ini 不存在")
            return

        try:
            with open(code2name_file, 'r', encoding='gbk', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    parts = line.split(',')
                    if len(parts) >= 2:
                        code = parts[0].strip()
                        name = parts[1].strip()
                        if code and name:
                            self._stock_names[code] = name
            logger.info(f"加载股票名称: {len(self._stock_names)} 只")
        except Exception as e:
            logger.error(f"加载股票名称失败: {e}")

    def get_stock_name(self, code: str) -> str:
        """获取股票名称"""
        code_clean = code.replace('.SH', '').replace('.SZ', '')
        return self._stock_names.get(code_clean, f"股票{code_clean}")

    def _load_infoharbor_block(self):
        infoharbor_file = os.path.join(self.hq_cache_dir, "infoharbor_block.dat")
        if not os.path.exists(infoharbor_file):
            logger.warning(f"infoharbor_block.dat 不存在: {infoharbor_file}")
            return

        with open(infoharbor_file, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()

        current_block = None
        current_prefix = None
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue

            if line.startswith('#ZS_') or line.startswith('#GN_') or line.startswith('#HY_') or line.startswith('#FG_'):
                parts = line.split(',')
                if len(parts) >= 2:
                    current_prefix = parts[0][1:3]
                    current_block = parts[0][4:]
            elif current_block and current_prefix:
                import re
                stock_codes = re.findall(r'[012]#(\d+)', line)
                for code in stock_codes:
                    block_name = f"{current_prefix}_{current_block}"
                    self._add_stock_block(code, block_name)

    def _load_block_gn(self):
        """加载系统概念板块 block_gn.dat"""
        block_gn_file = os.path.join(self.hq_cache_dir, "block_gn.dat")
        if not os.path.exists(block_gn_file):
            logger.warning(f"block_gn.dat 不存在: {block_gn_file}")
            return

        try:
            with open(block_gn_file, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()

            current_block = None
            for line in content.split('\n'):
                line = line.strip()
                if not line:
                    continue

                if line.startswith('#'):
                    current_block = line[1:].strip()
                elif current_block:
                    import re
                    stock_codes = re.findall(r'[012]#(\d+)', line)
                    for code in stock_codes:
                        self._add_stock_block(code, current_block)

            logger.info(f"加载系统概念板块: {block_gn_file}")
        except Exception as e:
            logger.error(f"加载 block_gn.dat 失败: {e}")

    def _load_custom_blocks(self):
        if not os.path.exists(self.block_dir):
            logger.warning(f"blocknew 目录不存在: {self.block_dir}")
            return

        for filename in os.listdir(self.block_dir):
            if filename.endswith('.blk'):
                block_name = filename[:-4]
                filepath = os.path.join(self.block_dir, filename)

                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        for line in f:
                            stock_code = line.strip()
                            if stock_code and not stock_code.startswith('#'):
                                self._add_stock_block(stock_code, block_name)
                except Exception as e:
                    logger.debug(f"加载板块文件失败 {filename}: {e}")

    def _add_stock_block(self, stock_code: str, block_name: str):
        normalized = self._normalize_code(stock_code)
        if not normalized:
            return
        if normalized not in self._stock_to_blocks:
            self._stock_to_blocks[normalized] = []
        if block_name not in self._stock_to_blocks[normalized]:
            self._stock_to_blocks[normalized].append(block_name)

        if block_name not in self._block_to_stocks:
            self._block_to_stocks[block_name] = []
        if normalized not in self._block_to_stocks[block_name]:
            self._block_to_stocks[block_name].append(normalized)

    def _normalize_code(self, code: str) -> str:
        if '.' in code:
            return code
        code_upper = code.upper().strip()
        if len(code_upper) > 6:
            code_upper = code_upper[-6:]
        code_upper = code_upper.zfill(6)
        if code_upper.startswith('6'):
            return f"{code_upper}.SH"
        elif code_upper.startswith(('0', '3')):
            return f"{code_upper}.SZ"
        return code

    def get_stock_blocks(self, stock_code: str) -> List[str]:
        seen = set()
        result = []
        for code in [stock_code, self._normalize_code(stock_code)]:
            for block in self._stock_to_blocks.get(code, []):
                if block not in seen:
                    seen.add(block)
                    result.append(block)
        return result

    def get_block_stocks(self, block_name: str) -> List[str]:
        return self._block_to_stocks.get(block_name, [])

    def get_all_blocks(self) -> Dict[str, List[str]]:
        return dict(self._block_to_stocks)


class TQDataFetcher:
    def __init__(self):
        self.tq = None
        self.connected = False
        self._connect()

    def _connect(self):
        try:
            from tqcenter import tq as tq_module
            init_files = [
                r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py",
                r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_launcher.py",
                r"D:\new_tdx64\PYPlugins\user\ddyj_monitor.py",
            ]
            tdx_init_path = None
            for f in init_files:
                if os.path.exists(f):
                    tdx_init_path = f
                    break
            if not tdx_init_path:
                logger.error("没有找到有效的TQ初始化文件")
                self.connected = False
                return
            result = tq_module.initialize(tdx_init_path)
            if result is None or result >= 0:
                self.tq = tq_module
                self.connected = True
                logger.info(f"TQ连接成功 (tqcenter), 使用: {tdx_init_path}")
            else:
                self.connected = False
                logger.warning(f"tqcenter初始化返回错误: {result}")
        except Exception as e:
            logger.warning(f"tqcenter连接失败: {e}")
            self.connected = False

    def fetch_quote(self, code: str) -> Optional[StockQuote]:
        if not self.connected:
            return None
        try:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if hasattr(self.tq, 'get_market_snapshot'):
                snapshot = self.tq.get_market_snapshot(code)
                if not snapshot:
                    return None
                return StockQuote(
                    code=code,
                    name=snapshot.get('stock_name', snapshot.get('name', '')),
                    last_price=float(snapshot.get('now', snapshot.get('last_price', 0))),
                    open=float(snapshot.get('open', 0)),
                    high=float(snapshot.get('high', 0)),
                    low=float(snapshot.get('low', 0)),
                    close=float(snapshot.get('now', snapshot.get('last_price', 0))),
                    volume=int(snapshot.get('vol', snapshot.get('volume', 0))),
                    amount=float(snapshot.get('amount', 0)),
                    bid_price1=float(snapshot.get('bid_price1', 0)),
                    bid_volume1=int(snapshot.get('bid_volume1', 0)),
                    ask_price1=float(snapshot.get('ask_price1', 0)),
                    ask_volume1=int(snapshot.get('ask_volume1', 0)),
                    timestamp=now_str,
                    source="TQ"
                )
            elif hasattr(self.tq, 'get_security_quotes'):
                market = 1 if code.startswith('6') else 0
                code_num = code.split('.')[0]
                data = self.tq.get_security_quotes([(market, code_num)])
                if not data:
                    return None
                d = data[0]
                return StockQuote(
                    code=code,
                    name=d.get('name', ''),
                    last_price=float(d.get('price', 0)),
                    open=float(d.get('open', 0)),
                    high=float(d.get('high', 0)),
                    low=float(d.get('low', 0)),
                    close=float(d.get('close', 0)),
                    volume=int(d.get('vol', 0)),
                    amount=float(d.get('amount', 0)),
                    bid_price1=float(d.get('bid1', 0)),
                    bid_volume1=int(d.get('bid_vol1', 0)),
                    ask_price1=float(d.get('ask1', 0)),
                    ask_volume1=int(d.get('ask_vol1', 0)),
                    timestamp=now_str,
                    source="TQ"
                )
            else:
                logger.warning(f"TQ没有get_market_snapshot或get_security_quotes方法")
                return None
        except Exception as e:
            logger.error(f"获取行情失败 {code}: {e}")
            return None

    def fetch_ticks(self, code: str, quote: StockQuote, count: int = 100) -> List[TickData]:
        ticks = []
        if not self.connected:
            return ticks
        try:
            ask1 = quote.ask_price1 if quote else 0
            bid1 = quote.bid_price1 if quote else 0

            if hasattr(self.tq, 'get_history_ticks'):
                raw_ticks = self.tq.get_history_ticks(code, count=count)
            else:
                market = 1 if code.startswith('6') else 0
                code_num = int(code.split('.')[0])
                raw_ticks = self.tq.get_history_ticks(market, code_num, count=count)

            if not raw_ticks:
                return ticks

            for tick in raw_ticks:
                direction = 0
                if isinstance(tick, dict):
                    tick_price = float(tick.get('price', 0))
                    tick_volume = int(tick.get('volume', 0))
                    tick_time = tick.get('time', '')
                else:
                    tick_price = getattr(tick, 'price', 0)
                    tick_volume = int(getattr(tick, 'volume', 0))
                    tick_time = getattr(tick, 'time', '')

                if ask1 > 0 and tick_price >= ask1:
                    direction = 1
                elif bid1 > 0 and tick_price <= bid1:
                    direction = 2

                ticks.append(TickData(
                    code=code,
                    price=tick_price,
                    volume=tick_volume,
                    turnover=tick_price * tick_volume,
                    direction=direction,
                    time=tick_time,
                ))
        except Exception as e:
            logger.debug(f"获取逐笔失败 {code}: {e}")
        return ticks

    def get_all_stocks(self) -> List[str]:
        if not self.connected:
            return []
        try:
            stocks = []
            for market in [0, 1]:
                for page in range(5):
                    data = self.tq.get_security_list(market, page)
                    if not data:
                        break
                    for s in data:
                        code = s.get('code', '')
                        if code:
                            stocks.append(f"{code}.{'SZ' if market == 0 else 'SH'}")
                    if len(data) < 100:
                        break
            logger.info(f"获取全市场股票: {len(stocks)} 只")
            return stocks
        except Exception as e:
            logger.error(f"获取全市场股票失败: {e}")
            return []


class MockDataGenerator:
    def __init__(self, get_stock_name_func=None):
        self.last_prices: Dict[str, float] = {}
        self._get_stock_name = get_stock_name_func or (lambda code: f"股票{code[:6]}")

    def generate_quote(self, code: str) -> StockQuote:
        if code not in self.last_prices:
            seed = sum(ord(c) * (i + 1) for i, c in enumerate(code))
            random.seed(seed)
            self.last_prices[code] = 10.0 + random.random() * 90

        random.seed(int(time.time() * 1000) % 1000000)
        price = self.last_prices[code]
        change = random.uniform(-0.02, 0.02)
        new_price = round(price * (1 + change), 2)
        self.last_prices[code] = new_price

        spread = new_price * 0.0002
        bid = round(new_price - spread, 2)
        ask = round(new_price + spread, 2)

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return StockQuote(
            code=code,
            name=self._get_stock_name(code),
            last_price=new_price,
            open=round(new_price * random.uniform(0.98, 1.02), 2),
            high=round(new_price * random.uniform(1.0, 1.05), 2),
            low=round(new_price * random.uniform(0.95, 1.0), 2),
            close=new_price,
            volume=random.randint(100000, 10000000),
            amount=random.uniform(10000000, 100000000),
            bid_price1=bid,
            bid_volume1=random.randint(100, 10000),
            ask_price1=ask,
            ask_volume1=random.randint(100, 10000),
            timestamp=now_str,
            source="MOCK"
        )

    def generate_ticks(self, code: str, quote: StockQuote, count: int = 20) -> List[TickData]:
        ticks = []
        base_price = quote.last_price if quote else 50.0
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        random.seed(int(time.time() * 1000) % 1000000)

        for i in range(count):
            price = round(base_price * random.uniform(0.999, 1.001), 2)
            volume = random.randint(100, 10000)
            direction = random.choice([1, 2, 3])
            ticks.append(TickData(
                code=code,
                price=price,
                volume=volume,
                turnover=price * volume,
                direction=direction,
                time=now_str,
            ))

        return ticks


class ConsumerAPI:
    _instance = None
    _lock = threading.Lock()

    def __init__(self, shm_buffer: SharedMemoryBuffer, block_loader: Optional[Any] = None):
        self.shm = shm_buffer
        self.block_loader = block_loader
        self._last_versions = {}
        self._last_check_time = 0
        self._health_status = "unknown"
        self._consecutive_stale = 0

    @classmethod
    def get_instance(cls, shm_buffer: Optional[SharedMemoryBuffer] = None, block_loader: Optional[Any] = None) -> "ConsumerAPI":
        with cls._lock:
            if cls._instance is None and shm_buffer:
                cls._instance = cls(shm_buffer, block_loader)
            return cls._instance

    @classmethod
    def reset_instance(cls):
        with cls._lock:
            cls._instance = None

    def get_stock_quote(self, code: str) -> Optional[Dict[str, Any]]:
        quote = self.shm.read_quote(code)
        return quote.to_dict() if quote else None

    def get_batch_quotes(self, codes: List[str]) -> Dict[str, Optional[Dict[str, Any]]]:
        return {code: self.get_stock_quote(code) for code in codes}

    def get_history_ticks(self, code: str, count: int = 100) -> List[Dict[str, Any]]:
        ticks = self.shm.read_ticks(code, count)
        return [t.to_dict() for t in ticks]

    def get_market_status(self) -> Dict[str, Any]:
        return {
            "timestamp": int(time.time()),
            "mode": DataMode.REAL.value if is_trading_time() else DataMode.MOCK.value,
            "trading_time": is_trading_time(),
        }

    def check_data_freshness(self, codes: List[str], max_stale_seconds: int = 10) -> Dict[str, Any]:
        now = time.time()
        if now - self._last_check_time < 1.0:
            return {
                "status": self._health_status,
                "stale_count": self._consecutive_stale,
                "last_check": self._last_check_time,
            }

        self._last_check_time = now
        fresh_count = 0
        stale_count = 0
        updated_codes = []

        for code in codes:
            quote = self.shm.read_quote(code)
            if not quote:
                stale_count += 1
                continue

            current_version = quote.version
            last_version = self._last_versions.get(code, 0)

            if current_version > last_version:
                fresh_count += 1
                updated_codes.append(code)

            self._last_versions[code] = current_version

        if fresh_count > 0:
            self._consecutive_stale = 0
            self._health_status = "healthy"
        else:
            self._consecutive_stale += 1
            if self._consecutive_stale >= 3:
                self._health_status = "stale"

        return {
            "status": self._health_status,
            "fresh_count": fresh_count,
            "stale_count": stale_count,
            "updated_codes": updated_codes,
            "consecutive_stale": self._consecutive_stale,
            "last_check": now,
        }

    def get_stock_blocks(self, code: str) -> List[str]:
        if self.block_loader:
            return self.block_loader.get_stock_blocks(code)
        return []

    def get_block_stocks(self, block_name: str) -> List[str]:
        assert self.block_loader is not None, "ConsumerAPI.block_loader is None! 请检查 init_consumer_only() 是否正确加载 BlockLoader。"
        return self.block_loader.get_block_stocks(block_name)

    def get_all_blocks(self) -> Dict[str, List[str]]:
        if not self.block_loader:
            logger.error(f"ConsumerAPI.block_loader is None! 无法获取板块数据。请检查 init_consumer_only() 是否正确加载 BlockLoader。")
            return {}
        return self.block_loader.get_all_blocks()


_consumer_api_instance: Optional[ConsumerAPI] = None


def get_consumer_api() -> Optional[ConsumerAPI]:
    return _consumer_api_instance


def init_consumer_only(shm_name: str = "tdx_l2_shared_mem") -> ConsumerAPI:
    global _consumer_api_instance
    if _consumer_api_instance is None:
        shm_buffer = SharedMemoryBuffer(name=shm_name)
        block_loader = BlockLoader()
        block_loader.load()
        _consumer_api_instance = ConsumerAPI(shm_buffer, block_loader)
    return _consumer_api_instance


class TDXUnifiedServer:
    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.data_mode = DataMode.REAL

        self.shm_buffer = SharedMemoryBuffer(
            name=self.config.get("shared_memory_name", "tdx_l2_shared_mem"),
            create=True
        )

        self.tq_fetcher: Optional[TQDataFetcher] = None
        self.mock_generator: Optional[MockDataGenerator] = None
        self.block_loader = BlockLoader()
        self.block_loader.load()
        self._init_data_source()

        self.monitor_stocks: List[str] = []
        self.poll_interval = self.config.get("poll_interval", 0.1)

        self.running = False
        self.collection_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()

        global _consumer_api_instance
        _consumer_api_instance = ConsumerAPI.get_instance(self.shm_buffer, self.block_loader)

        self.stats = {
            "start_time": time.time(),
            "total_updates": 0,
            "updates_per_second": 0.0,
        }
        self._update_counter = 0
        self._counter_lock = threading.Lock()

        logger.info(f"服务器初始化完成, 数据模式: {self.data_mode.value}")

    def _init_data_source(self):
        self.tq_fetcher = TQDataFetcher()
        if self.tq_fetcher.connected:
            self.mock_generator = None
            stocks = self.tq_fetcher.get_all_stocks()
            if stocks:
                self.monitor_stocks = stocks
                logger.info(f"TQ模式，全市场 {len(self.monitor_stocks)} 只股票")
            else:
                self.monitor_stocks = list(self.block_loader._stock_to_blocks.keys())
                logger.info(f"TQ模式，使用板块股票 {len(self.monitor_stocks)} 只")
        else:
            logger.warning("TQ连接失败，保持REAL模式等待重连")
            self.monitor_stocks = ["002370.SZ", "002625.SZ"]
        logger.info(f"数据源初始化完成, monitor_stocks数量={len(self.monitor_stocks)}")

    def _load_config(self, config_path: Optional[str]) -> dict:
        default_config = {
            "shared_memory_name": "tdx_l2_shared_mem",
            "poll_interval": 0.1,
            "monitor_stocks": ["002370.SZ", "002625.SZ"],
        }

        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    default_config.update(loaded)
                logger.info(f"配置加载: {config_path}")
            except Exception as e:
                logger.error(f"配置加载失败: {e}")

        return default_config

    def _check_and_switch_mode(self):
        if self.data_mode == DataMode.MOCK:
            if is_trading_time():
                self.data_mode = DataMode.REAL
                logger.info("交易时段，开始切换到REAL模式")
                if self.tq_fetcher is None:
                    self.tq_fetcher = TQDataFetcher()
                if self.tq_fetcher.connected:
                    self.mock_generator = None
                    self.monitor_stocks = self.tq_fetcher.get_all_stocks()
                    logger.info(f"切换到全市场模式: {len(self.monitor_stocks)} 只股票")
                else:
                    logger.warning("TQ连接失败，保持REAL模式等待重连")
                    self.monitor_stocks = ["002370.SZ", "002625.SZ"]
        else:
            if not is_trading_time():
                logger.info("非交易时段，不自动切换到MOCK，等待用户确认")

    def _collection_loop(self):
        logger.info(f"数据采集线程启动, 模式: 单线程顺序扫描")

        last_volumes = {}

        while not self.stop_event.is_set():
            try:
                if self.data_mode == DataMode.REAL and self.tq_fetcher and self.tq_fetcher.connected:
                    for code in self.monitor_stocks:
                        if self.stop_event.is_set():
                            break
                        try:
                            snapshot = self.tq_fetcher.tq.get_market_snapshot(code)
                            if not snapshot or snapshot.get('last_price', 0) <= 0:
                                continue

                            blocks = self.block_loader.get_stock_blocks(code)
                            current_vol = snapshot.get('volume', 0)
                            last_vol = last_volumes.get(code, 0)

                            if current_vol > last_vol:
                                ticks = self.tq_fetcher.fetch_ticks(code, snapshot)
                                if ticks:
                                    self.shm_buffer.write_ticks(code, ticks)
                                last_volumes[code] = current_vol

                            with self._counter_lock:
                                self._update_counter += 1

                        except Exception as e:
                            logger.debug(f"采集 {code} 失败: {e}")

                time.sleep(0.01)

            except Exception as e:
                logger.error(f"数据采集异常: {e}")
                time.sleep(1)

        logger.info("数据采集线程停止")

    def _stats_loop(self):
        last_count = 0
        while not self.stop_event.is_set():
            time.sleep(1)
            with self._counter_lock:
                current = self._update_counter
            self.stats["updates_per_second"] = current - last_count
            last_count = current
            self.stats["total_updates"] = current

    def start(self):
        if self.running:
            logger.warning("服务器已在运行")
            return

        self.running = True
        self.stop_event.clear()

        self.collection_thread = threading.Thread(target=self._collection_loop, daemon=True, name="CollectionThread")
        self.collection_thread.start()

        self.stats_thread = threading.Thread(target=self._stats_loop, daemon=True, name="StatsThread")
        self.stats_thread.start()

        logger.info("服务器启动成功")

    def stop(self):
        if not self.running:
            return

        logger.info("正在停止服务器...")
        self.running = False
        self.stop_event.set()

        if self.collection_thread:
            self.collection_thread.join(timeout=5)

        if self.tq_fetcher and self.tq_fetcher.tq:
            try:
                if hasattr(self.tq_fetcher.tq, 'close'):
                    self.tq_fetcher.tq.close()
                elif hasattr(self.tq_fetcher.tq, 'TQDataClose'):
                    self.tq_fetcher.tq.TQDataClose()
            except Exception as e:
                logger.warning(f"关闭tqcenter连接失败: {e}")

        self.shm_buffer.close()
        logger.info("服务器已停止")

    def get_status(self) -> Dict[str, Any]:
        uptime = time.time() - self.stats["start_time"]
        return {
            "running": self.running,
            "data_mode": self.data_mode.value,
            "uptime_seconds": int(uptime),
            "monitor_stocks_count": len(self.monitor_stocks),
            "poll_interval": self.poll_interval,
            "updates_per_second": self.stats["updates_per_second"],
            "total_updates": self.stats["total_updates"],
        }


_server_instance: Optional[TDXUnifiedServer] = None


def main():
    global _server_instance

    signal.signal(signal.SIGINT, lambda s, f: _shutdown())
    signal.signal(signal.SIGTERM, lambda s, f: _shutdown())

    logger.info("=" * 60)
    logger.info("通达信统一数据服务器 - 集成消费业务版本")
    logger.info("=" * 60)

    _server_instance = TDXUnifiedServer()
    _server_instance.start()

    try:
        while _server_instance.running:
            logger.info("主循环检查: running=True")
            time.sleep(5)
            status = _server_instance.get_status()
            logger.info(
                f"状态: mode={status['data_mode']}, "
                f"更新={status['updates_per_second']}/秒, "
                f"运行时长={status['uptime_seconds']}秒"
            )
        logger.info(f"主循环退出: running={_server_instance.running}")
    except KeyboardInterrupt:
        logger.info("键盘中断")
    except Exception as e:
        logger.error(f"主循环异常: {e}", exc_info=True)
    finally:
        _shutdown()


def _shutdown():
    global _server_instance
    logger.info("收到关闭信号")
    if _server_instance:
        _server_instance.stop()
    sys.exit(0)


if __name__ == "__main__":
    main()
