#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 通达信数据服务器启动器

import os
import sys
import re
import psutil

os.chdir(r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

import singleton
if not singleton.check_single_instance():
    print("已有服务器实例在运行，退出...")
    sys.exit(0)

from tqcenter import tq
import json
import time
import signal
import logging
import threading
from datetime import datetime, time as dt_time, timedelta
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from tdx_unified_server_with_consumer import SharedMemoryBuffer, TickData, StockQuote, BlockLoader
from ddyj_single_file import BlockNameMapper

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(r"D:\new_tdx64\PYPlugins\user\tdx_server_consumer.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TDXServer")

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/51ae198e-c503-47d4-8c9d-6c10ecc38cd1"

def send_feishu(msg):
    try:
        import requests
        data = {"msg_type": "text", "content": {"text": msg}}
        requests.post(FEISHU_WEBHOOK, json=data, timeout=5)
    except Exception as e:
        logger.error(f"飞书通知失败: {e}")

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\shared"
TICKS_DIR = os.path.join(DATA_DIR, "ticks")
TDX_DIR = r"D:\new_tdx64\T0002"
CONFIG_TXT = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"

TRADING_START = dt_time(9, 15)
TRADING_END = dt_time(15, 5)

POLL_INTERVAL = 0.1
BATCH_SIZE = 100
TICKS_MAX_COUNT = 100
FETCH_THREADS = 10

alias_to_block = {
    "持仓": "CC",
    "前高异动": "QGYD",
    "放量回调": "FLHD",
    "天量预警": "TLYJ",
}


def is_trading_time() -> bool:
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    current_time = now.time()
    return TRADING_START <= current_time <= TRADING_END


class TDXDataServer:
    def __init__(self):
        self.running = False
        self.stop_event = threading.Event()
        self.monitored_stocks = []
        self.snapshot_cache = {}
        self.prev_volume = {}
        self.current_batch_idx = 0
        self._snapshot_versions = {}
        self._config_mtime = 0
        self._health_check_fail_count = 0
        self._alert_sent = False
        self._last_alert_time = 0
        self._alert_interval = 300
        self.stats = {
            "start_time": time.time(),
            "total_snapshots": 0,
            "total_ticks": 0,
        }
        self.tq = None
        self.shm_buffer = None
        self.block_loader = BlockLoader(TDX_DIR)
        self.block_loader.load()
        self.block_mapper = BlockNameMapper()
        self.block_mapper.set_api_provider(self.block_loader.get_block_stocks)
        self.block_mapper._loaded = True
        self._stock_name_cache = OrderedDict()
        self._stock_name_cache_max_size = 1000
        self.executor = None
        self._last_config_check = 0

    def _init_tq(self) -> bool:
        try:
            tq._initialized = False
            tq.run_id = -1
            init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
            if not os.path.exists(init_path):
                init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_launcher.py"
            if not os.path.exists(init_path):
                init_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor.py"
            if not os.path.exists(init_path):
                logger.error(f"没有找到有效的TQ初始化文件")
                return False
            logger.info(f"使用初始化文件: {init_path}")
            result = tq.initialize(init_path)
            if tq.run_id >= 0:
                self.tq = tq
                logger.info(f"TQ初始化成功, run_id: {tq.run_id}")
                
                self.shm_buffer = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=True)
                logger.info("共享内存初始化成功")
                return True
            else:
                logger.warning(f"TQ初始化返回ID小于0，检查是否已有策略运行...")
                if self._check_existing_tq_working():
                    logger.info("检测到TQ数据正在更新，复用现有TQ连接")
                    self.tq = tq
                    self.shm_buffer = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)
                    logger.info("共享内存连接成功（复用模式）")
                    return True
                else:
                    logger.error(f"TQ初始化失败, run_id: {tq.run_id}")
                    return False
        except Exception as e:
            logger.error(f"TQ初始化异常: {e}")
            if self._check_existing_tq_working():
                logger.info("检测到TQ数据正在更新，复用现有TQ连接")
                self.tq = tq
                self.shm_buffer = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)
                logger.info("共享内存连接成功（复用模式）")
                return True
            return False
    
    def _check_existing_tq_working(self) -> bool:
        try:
            if not is_trading_time():
                logger.info("非交易时段，不需要检测TQ状态")
                return True
            
            logger.info("检测TQ是否可用...")
            
            try:
                shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)
                quote = shm.read_quote("000001.SZ")
                if quote and quote.last_price > 0:
                    logger.info(f"共享内存数据正常: 000001.SZ price={quote.last_price}")
                    shm.close()
                    return True
                shm.close()
            except Exception as e:
                logger.debug(f"共享内存检测失败: {e}")
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] and 'python' in proc.info['name'].lower():
                        cmdline = ' '.join(proc.info.get('cmdline', []))
                        if 'tdx_server_launcher' in cmdline or 'ddyj_monitor' in cmdline:
                            if proc.pid != os.getpid():
                                logger.info(f"发现其他TQ策略进程: PID={proc.pid}, cmdline={cmdline[:50]}...")
                                return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            logger.warning("无法确认TQ状态")
            return False
            
        except Exception as e:
            logger.error(f"检测TQ状态异常: {e}")
            return False
    
    def load_config(self) -> bool:
        try:
            logger.info("加载配置文件...")
        except Exception as e:
            logger.error(f"加载配置失败: {e}")

        return self._load_stocks()

    def _load_stocks(self) -> bool:
        stocks = set()

        if os.path.exists(CONFIG_TXT):
            try:
                with open(CONFIG_TXT, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue

                        try:
                            block_stocks = self.block_mapper.resolve_block_expression(line)
                            stocks.update(block_stocks)
                        except Exception as e:
                            logger.error(f"解析配置行失败 '{line}': {e}")

                logger.info(f"从配置文件添加 {len(stocks)} 只股票")
            except Exception as e:
                logger.error(f"读取配置文件失败: {e}")
                return False

        if not stocks:
            zxg_path = os.path.join(TDX_DIR, "blocknew", "ZXG.blk")
            if os.path.exists(zxg_path):
                zxg_stocks = self._parse_blk_file(zxg_path)
                stocks.update(zxg_stocks)
                logger.info(f"从自选股添加 {len(zxg_stocks)} 只股票")

            zccg_path = os.path.join(TDX_DIR, "blocknew", "ZCCG.blk")
            if os.path.exists(zccg_path):
                zccg_stocks = self._parse_blk_file(zccg_path)
                stocks.update(zccg_stocks)
                logger.info(f"从持仓添加 {len(zccg_stocks)} 只股票")

        old_count = len(self.monitored_stocks)
        self.monitored_stocks = list(stocks)
        new_count = len(self.monitored_stocks)

        if old_count != new_count:
            logger.info(f"监控股票池变更: {old_count} -> {new_count} 只")
            self._reset_volumes()

        logger.info(f"监控股票池: {len(self.monitored_stocks)} 只")
        return True

    def _load_block_stocks(self, stocks: set, block_name: str) -> None:
        block_dir = os.path.join(TDX_DIR, "blocknew")

        file_stocks = self._get_block_stocks_from_file(block_name, block_dir)
        logger.info(f"板块 {block_name}: 文件获取 {len(file_stocks)} 只")
        if file_stocks:
            stocks.update(file_stocks)
            return

        loader_stocks = self.block_loader.get_block_stocks(alias_to_block.get(block_name, block_name))
        logger.info(f"板块 {block_name}: BlockLoader获取 {len(loader_stocks)} 只")
        if loader_stocks:
            stocks.update(loader_stocks)
            return

        import tqcenter as tq_module
        tq = self.tq if self.tq else getattr(tq_module, 'tq', None)
        if not tq:
            return
        tq_stocks = self._get_tq_block_stocks(block_name)
        logger.info(f"板块 {block_name}: TQ获取 {len(tq_stocks)} 只")
        if tq_stocks:
            stocks.update(tq_stocks)

    def _get_block_stocks_from_file(self, block_name: str, block_dir: str) -> list:
        stocks = []

        if not os.path.exists(block_dir):
            return stocks

        blk_files = {}
        short_names = {}
        for fname in os.listdir(block_dir):
            if fname.endswith('.blk'):
                full_name = fname[:-4]
                blk_files[full_name] = os.path.join(block_dir, fname)
                if full_name.startswith("ZBSJXXXXXX"):
                    short_name = full_name[10:].rstrip('_1').rstrip('_0')
                    short_names[short_name] = full_name
                elif full_name.endswith('_1'):
                    short_names[full_name[:-2]] = full_name
                elif full_name.endswith('_0'):
                    short_names[full_name[:-2]] = full_name

        mapped_name = alias_to_block.get(block_name, block_name)

        blk_path = None
        if mapped_name in blk_files:
            blk_path = blk_files[mapped_name]
        elif block_name in short_names:
            blk_path = blk_files.get(short_names[block_name])
        elif block_name == "zxg" and "ZXG" in blk_files:
            blk_path = blk_files["ZXG"]
        elif block_name in ("自选股", "策略自选") and "策略自选" in blk_files:
            blk_path = blk_files["策略自选"]
        elif block_name in ("CC", "持仓") and "ZCCG" in blk_files:
            blk_path = blk_files["ZCCG"]

        if not blk_path or not os.path.exists(blk_path):
            return stocks

        try:
            with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()

            codes = []
            if '\n' in content:
                codes = [line.strip() for line in content.split('\n') if line.strip()]
            elif ',' in content:
                codes = [c.strip() for c in content.split(',') if c.strip()]
            else:
                codes = [content.strip()]

            for code in codes:
                if not code or len(code) < 6:
                    continue
                stock_code = code[:6]
                market = "SH" if stock_code.startswith("6") else "SZ"
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)

        except Exception as e:
            logger.debug(f"读取板块文件 {block_name} 失败: {e}")

        return stocks

    def _get_tq_block_stocks(self, block_name: str) -> list:
        import tqcenter as tq_module
        tq = self.tq if self.tq else getattr(tq_module, 'tq', None)
        if not tq:
            logger.warning(f"板块 {block_name}: tq对象为空")
            return []

        stocks = []
        for block_type in [11, 12]:
            try:
                if hasattr(tq, 'get_stock_list_in_sector'):
                    result = tq.get_stock_list_in_sector(block_name, block_type=block_type)
                if result:
                    for code in result:
                        if len(code) >= 6:
                            market = "SH" if code.startswith("6") else "SZ"
                            stocks.append(f"{code[:6]}.{market}")
                    if stocks:
                        break
            except Exception as e:
                pass

        if not stocks:
            try:
                if hasattr(tq, 'get_stock_list_in_sector'):
                    result = tq.get_stock_list_in_sector(block_name)
                    if result:
                        for code in result:
                            if len(code) >= 6:
                                market = "SH" if code.startswith("6") else "SZ"
                                stocks.append(f"{code[:6]}.{market}")
            except Exception as e:
                pass

        return stocks

    def _parse_expression(self, expr: str) -> set:
        expr = expr.strip()
        if not expr:
            return set()

        tokens = self._tokenize(expr)
        return self._evaluate(tokens)

    def _tokenize(self, expr: str) -> list:
        tokens = []
        i = 0
        while i < len(expr):
            if expr[i] in (' ', '\t'):
                i += 1
            elif expr[i] == '(':
                tokens.append(('LPAREN', '('))
                i += 1
            elif expr[i] == ')':
                tokens.append(('RPAREN', ')'))
                i += 1
            else:
                j = i
                while j < len(expr) and expr[j] not in '() \t':
                    j += 1
                if j > i:
                    word = expr[i:j]
                    if re.match(r'^(?:and|or|且|或)$', word):
                        if word in ('and', '且'):
                            tokens.append(('AND', 'and'))
                        else:
                            tokens.append(('OR', 'or'))
                    else:
                        tokens.append(('BLOCK', word))
                    i = j
                else:
                    i += 1
        return tokens

    def _evaluate(self, tokens: list) -> set:
        return self._parse_or(tokens, 0)[0]

    def _parse_or(self, tokens: list, pos: int) -> tuple:
        left, pos = self._parse_and(tokens, pos)
        while pos < len(tokens) and tokens[pos][0] == 'OR':
            pos += 1
            right, pos = self._parse_and(tokens, pos)
            left = left.union(right)
        return left, pos

    def _parse_and(self, tokens: list, pos: int) -> tuple:
        left, pos = self._parse_primary(tokens, pos)
        while pos < len(tokens) and tokens[pos][0] == 'AND':
            pos += 1
            right, pos = self._parse_primary(tokens, pos)
            left = left.intersection(right)
        return left, pos

    def _parse_primary(self, tokens: list, pos: int) -> tuple:
        if pos >= len(tokens):
            return set(), pos

        token = tokens[pos]
        if token[0] == 'LPAREN':
            pos += 1
            result, pos = self._parse_or(tokens, pos)
            if pos < len(tokens) and tokens[pos][0] == 'RPAREN':
                pos += 1
            return result, pos
        elif token[0] == 'BLOCK':
            block_name = token[1].strip()
            if not block_name:
                return set(), pos + 1
            stocks = set()
            self._load_block_stocks(stocks, block_name)
            return stocks, pos + 1
        else:
            return set(), pos + 1

    def _load_block_intersection(self, stocks: set, blocks: list) -> None:
        if not blocks:
            return

        first_stocks = set()
        self._load_block_stocks(first_stocks, blocks[0])

        for block_name in blocks[1:]:
            block_stocks = set()
            self._load_block_stocks(block_stocks, block_name)
            first_stocks = first_stocks.intersection(block_stocks)

        stocks.update(first_stocks)

    def _load_block_union(self, stocks: set, blocks: list) -> None:
        for block_name in blocks:
            self._load_block_stocks(stocks, block_name.strip())

    def _parse_blk_file(self, filepath: str):
        stocks = []
        try:
            with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
            
            codes = []
            if '\n' in content:
                codes = [line.strip() for line in content.split('\n') if line.strip()]
            elif ',' in content:
                codes = [c.strip() for c in content.split(',') if c.strip()]
            else:
                codes = [content.strip()]
            
            for code in codes:
                if not code or len(code) < 6:
                    continue
                code = code.strip()
                if len(code) == 7:
                    market_code = code[0]
                    stock_code = code[1:7]
                    market = "SH" if market_code == '1' else "SZ"
                else:
                    stock_code = code[:6]
                    market = "SH" if stock_code.startswith("6") else "SZ"
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)
        except Exception as e:
            logger.error(f"解析板块文件失败 {filepath}: {e}")
        
        return stocks

    def _reset_volumes(self) -> None:
        self.prev_volume = {}
        self.snapshot_cache = {}
        self.current_batch_idx = 0
        logger.info("已重置成交量追踪（配置变更后）")

    def _check_config_reload(self) -> bool:
        if not os.path.exists(CONFIG_TXT):
            return False

        now = time.time()
        if now - self._last_config_check < 5:
            return False
        self._last_config_check = now

        try:
            mtime = os.path.getmtime(CONFIG_TXT)
            if mtime != self._config_mtime:
                self._config_mtime = mtime
                logger.info(f"检测到配置文件变更，重新加载...")
                if self.load_config():
                    logger.info(f"配置热加载成功，监控 {len(self.monitored_stocks)} 只股票")
                    return True
        except Exception as e:
            logger.debug(f"检查配置文件变更失败: {e}")
        return False
    
    def fetch_snapshot_batch(self) -> None:
        if not self.monitored_stocks:
            logger.warning("fetch_snapshot_batch: monitored_stocks为空")
            return
        if not self.tq:
            logger.warning("fetch_snapshot_batch: tq为空")
            return

        start = self.current_batch_idx
        end = min(start + BATCH_SIZE, len(self.monitored_stocks))
        batch_codes = self.monitored_stocks[start:end]

        if self.executor is None:
            self.executor = ThreadPoolExecutor(max_workers=FETCH_THREADS)

        futures = {self.executor.submit(self._get_snapshot_safe, code): code for code in batch_codes}
        for future in as_completed(futures):
                code = futures[future]
                try:
                    snapshot = future.result()
                    if snapshot:
                        self._process_snapshot(code, snapshot)
                except Exception as e:
                    logger.debug(f"处理 {code} 失败: {e}")

        self.current_batch_idx = end if end < len(self.monitored_stocks) else 0
        self.stats["total_snapshots"] += len(batch_codes)

    def _get_snapshot_safe(self, code: str):
        try:
            return self._get_snapshot(code)
        except Exception as e:
            logger.debug(f"获取快照异常 {code}: {e}")
            return None
    
    def _get_snapshot(self, code: str):
        try:
            if hasattr(self.tq, 'get_market_snapshot'):
                snapshot = self.tq.get_market_snapshot(code)
                if snapshot:
                    result = dict(snapshot) if not isinstance(snapshot, dict) else snapshot
                    return result
                else:
                    logger.debug(f"获取快照返回空 {code}")
            else:
                logger.warning(f"TQ没有get_market_snapshot方法")
            return None
        except Exception as e:
            logger.error(f"获取快照失败 {code}: {e}")
            return None
    
    def _process_snapshot(self, code: str, snapshot) -> None:
        if isinstance(snapshot, dict):
            price = float(snapshot.get("Now") or snapshot.get("last_price") or 0)
            current_vol = int(snapshot.get("Volume") or snapshot.get("volume") or 0)
        else:
            price = float(getattr(snapshot, 'Now', 0) or getattr(snapshot, 'last_price', 0) or 0)
            current_vol = int(getattr(snapshot, 'Volume', 0) or getattr(snapshot, 'volume', 0) or 0)

        if not price or not current_vol:
            logger.debug(f"跳过无效快照 {code}: price={price}, vol={current_vol}")
            return

        self.snapshot_cache[code] = snapshot

        prev_vol = self.prev_volume.get(code, 0)
        if prev_vol > 0 and current_vol > prev_vol:
            vol_change = current_vol - prev_vol
            self._fetch_and_save_ticks(code, snapshot, vol_change)

        self.prev_volume[code] = current_vol
        self._save_snapshot(code, snapshot)
    
    def _fetch_and_save_ticks(self, code: str, snapshot, vol_change: int) -> None:
        pass
    
    def _save_ticks_to_shm(self, code: str, ticks: list) -> None:
        if not self.shm_buffer:
            return
        
        try:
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
                logger.debug(f"写入共享内存逐笔数据: {code} {len(tick_objects)}条")
        except Exception as e:
            logger.debug(f"写入共享内存逐笔数据失败 {code}: {e}")
    
    def _save_ticks(self, code: str, ticks: list) -> None:
        os.makedirs(TICKS_DIR, exist_ok=True)
        ticks_file = os.path.join(TICKS_DIR, f"{code.replace('.', '_')}.json")
        
        try:
            all_ticks = []
            if os.path.exists(ticks_file):
                with open(ticks_file, 'r', encoding='utf-8') as f:
                    all_ticks = json.load(f)
            
            existing_times = {t.get('time', '') for t in all_ticks}
            for tick in ticks:
                tick_time = tick.get('time', '')
                if tick_time and tick_time not in existing_times:
                    all_ticks.append(tick)
            
            all_ticks = sorted(all_ticks, key=lambda x: x.get('time', ''), reverse=True)
            all_ticks = all_ticks[:TICKS_MAX_COUNT]
            
            with open(ticks_file, 'w', encoding='utf-8') as f:
                json.dump(all_ticks, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.debug(f"保存逐笔数据失败 {code}: {e}")

    def _get_price(self, snapshot) -> float:
        if isinstance(snapshot, dict):
            return float(snapshot.get("last_price", 0) or snapshot.get("Now", 0) or 0)
        else:
            return float(getattr(snapshot, 'last_price', 0) or getattr(snapshot, 'Now', 0) or 0)
    
    def _get_attr(self, obj, name, default=0):
        if isinstance(obj, dict):
            val = obj.get(name, default)
        else:
            val = getattr(obj, name, default)
        return val if val is not None else default
    
    def _get_stock_name_with_cache(self, code: str) -> str:
        if code in self._stock_name_cache:
            self._stock_name_cache.move_to_end(code)
            return self._stock_name_cache[code]

        name_from_block = self.block_loader.get_stock_name(code)
        if name_from_block and not name_from_block.startswith("股票"):
            self._stock_name_cache[code] = name_from_block
            if len(self._stock_name_cache) > self._stock_name_cache_max_size:
                self._stock_name_cache.popitem(last=False)
            return name_from_block

        if self.tq:
            try:
                info = self.tq.get_stock_info(code)
                if info:
                    name = info.get('Name') or info.get('name') or info.get('stock_name', '')
                    if name:
                        self._stock_name_cache[code] = name
                        if len(self._stock_name_cache) > self._stock_name_cache_max_size:
                            self._stock_name_cache.popitem(last=False)
                        return name
            except Exception as e:
                logger.debug(f"获取股票名称失败 {code}: {e}")

        self._stock_name_cache[code] = name_from_block
        if len(self._stock_name_cache) > self._stock_name_cache_max_size:
            self._stock_name_cache.popitem(last=False)
        return name_from_block

    def _health_check(self) -> None:
        if not self.shm_buffer:
            logger.warning("健康检查: 共享内存未初始化")
            self._health_check_fail_count += 1
            return

        sample_codes = list(self.monitored_stocks)[:3]
        has_error = False
        for code in sample_codes:
            quote = self.shm_buffer.read_quote_raw(code)
            if quote is None:
                logger.warning(f"健康检查: {code} 共享内存读取失败")
                has_error = True
                continue
            if quote.code != code:
                logger.warning(f"健康检查: {code} 数据错乱，读取到 {quote.code}")
                has_error = True
            if not quote.name or quote.name.startswith("股票"):
                logger.warning(f"健康检查: {code} 名称异常: {quote.name}")
                has_error = True

        if has_error:
            self._health_check_fail_count += 1
            if self._health_check_fail_count >= 3 and not self._alert_sent:
                now = time.time()
                if now - self._last_alert_time >= self._alert_interval:
                    msg = f"{datetime.now().strftime('%H:%M')} 服务器无法正常工作，请重新启动。"
                    send_feishu(msg)
                    logger.warning(f"发送飞书报警: {msg}")
                    self._alert_sent = True
                    self._last_alert_time = now
        else:
            self._health_check_fail_count = 0
            self._alert_sent = False

    def _save_snapshot(self, code: str, snapshot) -> None:
        try:
            if isinstance(snapshot, dict):
                volume = int(snapshot.get('Volume') or snapshot.get('volume') or 0)
                amount = float(snapshot.get('Amount') or snapshot.get('amount') or 0)
            else:
                volume = int(getattr(snapshot, 'Volume', 0) or getattr(snapshot, 'volume', 0) or 0)
                amount = float(getattr(snapshot, 'Amount', 0) or getattr(snapshot, 'amount', 0) or 0)

            quote = StockQuote(
                code=code,
                name=self._get_stock_name_with_cache(code),
                last_price=float(self._get_attr(snapshot, 'Now') or self._get_attr(snapshot, 'last_price', 0)),
                open=float(self._get_attr(snapshot, 'open', 0)),
                high=float(self._get_attr(snapshot, 'high', 0)),
                low=float(self._get_attr(snapshot, 'low', 0)),
                close=float(self._get_attr(snapshot, 'last_close', 0)),
                volume=volume,
                amount=amount,
                bid_price1=float(self._get_attr(snapshot, 'bid_price1', 0) or 0),
                bid_volume1=int(self._get_attr(snapshot, 'bid_volume1', 0) or 0),
                ask_price1=float(self._get_attr(snapshot, 'ask_price1', 0) or 0),
                ask_volume1=int(self._get_attr(snapshot, 'ask_volume1', 0) or 0),
                timestamp=str(time.time()),
                source="tdx_server",
                version=self._get_next_version(code),
            )

            self.shm_buffer.write_quote(quote)

            # 自检：写入后立即读取验证
            verify_quote = self.shm_buffer.read_quote(code)
            if verify_quote is None:
                logger.error(f"自检失败: {code} 写入后无法读取")
                self._write_fail_count = getattr(self, '_write_fail_count', 0) + 1
                if self._write_fail_count >= 3:
                    now = datetime.now().strftime("%H:%M")
                    msg = f"{now} 服务器共享内存写入异常，请检查。"
                    send_feishu(msg)
                    self._write_fail_count = 0
            elif verify_quote.code != code:
                logger.error(f"自检失败: {code} 数据错乱，读取到 {verify_quote.code}")
                self._write_fail_count = getattr(self, '_write_fail_count', 0) + 1
            elif abs(verify_quote.last_price - quote.last_price) > 0.01:
                logger.error(f"自检失败: {code} 价格不匹配，写入={quote.last_price}，读取={verify_quote.last_price}")
                self._write_fail_count = getattr(self, '_write_fail_count', 0) + 1
            else:
                self._write_fail_count = 0

        except Exception as e:
            logger.error(f"保存快照失败 {code}: {e}")

    def _get_next_version(self, code: str) -> int:
        self._snapshot_versions[code] = self._snapshot_versions.get(code, 0) + 1
        return self._snapshot_versions[code]

    def _main_loop(self) -> None:
        logger.info(f"主循环启动, 批次大小: {BATCH_SIZE}")
        self._config_mtime = os.path.getmtime(CONFIG_TXT) if os.path.exists(CONFIG_TXT) else 0
        last_status_time = 0

        while not self.stop_event.is_set():
            try:
                if not is_trading_time():
                    self.stop_event.wait(60)
                    continue

                self._check_config_reload()
                self.fetch_snapshot_batch()

                now = time.time()
                if now - last_status_time >= 10:
                    self._health_check()
                    logger.info(f"状态: 监控股票: {len(self.monitored_stocks)}, 快照版本数: {len(self._snapshot_versions)}")
                    last_status_time = now

                self.stop_event.wait(0.01)

            except Exception as e:
                logger.error(f"主循环异常: {e}")
                self.stop_event.wait(1)

        logger.info("主循环停止")
    
    def start(self) -> None:
        if self.running:
            logger.warning("服务器已在运行")
            return
        
        self.stop_event.clear()
        
        logger.info("=" * 60)
        logger.info("TDX Data Server 启动中...")
        logger.info("=" * 60)
        
        retry_delay = 10
        
        while not self.stop_event.is_set():
            if not is_trading_time():
                logger.info("非交易时段，等待...")
                self.stop_event.wait(60)
                continue
            
            if self._init_tq():
                break
            
            logger.warning(f"TQ初始化失败，{retry_delay}秒后重试...")
            self.stop_event.wait(retry_delay)
            retry_delay = min(retry_delay * 2, 60)
        
        if self.stop_event.is_set():
            return
        
        self.load_config()

        self.running = True
        self._main_loop()
    
    def stop(self) -> None:
        logger.info("服务器停止中...")
        self.running = False
        self.stop_event.set()
        if self.executor:
            self.executor.shutdown(wait=True)
            self.executor = None
        if self.tq:
            try:
                self.tq.close()
            except:
                pass


def main():
    server = TDXDataServer()
    
    def signal_handler(signum, frame):
        server.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=" * 60)
    logger.info("TDX Data Server 守护进程启动")
    logger.info("=" * 60)
    logger.info(f"交易时段: {TRADING_START} - {TRADING_END}")
    
    while True:
        try:
            if is_trading_time():
                logger.info("进入交易时段，启动服务器...")
                server.start()
                logger.info("服务器已停止，等待下一个交易时段...")
            else:
                now = datetime.now()
                if now.weekday() >= 5:
                    logger.info(f"周末休市，等待周一开盘...")
                    time.sleep(3600)
                else:
                    current_time = now.time()
                    if current_time < TRADING_START:
                        wait_seconds = (datetime.combine(now.date(), TRADING_START) - now).total_seconds()
                        logger.info(f"非交易时段，等待 {int(wait_seconds)} 秒后开盘...")
                    else:
                        wait_seconds = (datetime.combine(now.date() + timedelta(days=1), TRADING_START) - now).total_seconds()
                        logger.info(f"今日已收盘，等待明日开盘...")
                    
                    time.sleep(min(wait_seconds, 300))
        except KeyboardInterrupt:
            logger.info("收到中断信号，退出...")
            break
        except Exception as e:
            logger.error(f"主循环异常: {e}")
            time.sleep(10)


if __name__ == "__main__":
    main()
