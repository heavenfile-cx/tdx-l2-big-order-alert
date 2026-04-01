#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大单预警系统 - 单一文件完整实现
基于ConsumerAPI获取数据

重要：所有数据必须从服务器（ConsumerAPI）获取，禁止直接从通达信本地缓存或其他数据源读取，
以保证多个消费业务的数据一致性。
"""

import asyncio
import logging
import logging.handlers
import signal
import sys
import time
import json
import struct
import threading
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List, Callable
from enum import Enum
import requests
import os
import csv

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import init_consumer_only, get_consumer_api
from shared_storage import get_shared_storage, SnapshotData


# ==================== 数据模型 ====================
class AlertType(Enum):
    """预警类型"""
    BIG_ORDER_BUY = "大单买入"
    BIG_ORDER_SELL = "大单卖出"
    VOLUME_SPIKE = "放量"
    PRICE_BREAK = "突破"
    CROSS_SECTION = "金叉"
    DEATH_CROSS = "死叉"
    NEWS_IMPACT = "新闻影响"


class Direction(Enum):
    """交易方向"""
    BUY = 1
    SELL = 2


class StrategySignal:
    """策略信号"""

    def __init__(self, stock_code: str, stock_name: str, signal_type: str,
                 alert_type: AlertType, direction: Direction, price: float, volume: int,
                 amount: float, trigger_time: datetime, status: str = "active",
                 signal_id: str = None, update_time: datetime = None):
        self.stock_code = stock_code
        self.stock_name = stock_name
        self.signal_type = signal_type
        self.alert_type = alert_type
        self.direction = direction
        self.price = price
        self.volume = volume
        self.amount = amount
        self.trigger_time = trigger_time
        self.status = status
        self.signal_id = signal_id or str(uuid.uuid4())
        self.update_time = update_time or datetime.now()


class MarketSnapshot:
    """市场快照"""

    def __init__(self, code: str, name: str, price: float, volume: int,
                 amount: float, open: float, high: float, low: float,
                 pre_close: float, timestamp: datetime, direction: Direction = None):
        self.code = code
        self.name = name
        self.price = price
        self.volume = volume
        self.amount = amount
        self.open = open
        self.high = high
        self.low = low
        self.pre_close = pre_close
        self.timestamp = timestamp
        self.direction = direction


class DataFilter:
    """数据过滤器"""

    def __init__(self):
        self.filter_fund = True
        self.filter_new_third_board = True
        self.filter_us_stock = True
        self.logger = logging.getLogger(__name__ + ".DataFilter")

    def is_valid_stock(self, code: str) -> bool:
        """检查股票代码是否有效"""
        if not code:
            return False

        if code.startswith("16") or code.startswith("15") or code.startswith("168"):
            self.logger.debug(f"过滤基金: {code}")
            return False

        if code.startswith("030"):
            self.logger.debug(f"过滤新三板: {code}")
            return False

        if "#" in code or code.startswith("74"):
            self.logger.debug(f"过滤美股: {code}")
            return False

        return True

    def is_valid_price(self, price: float) -> bool:
        """检查价格是否有效"""
        return price > 0

    def is_valid_volume(self, volume: int) -> bool:
        """检查成交量是否有效"""
        return volume > 0

    def filter_market_data(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """过滤市场数据"""
        code = data.get("code", "")

        if not self.is_valid_stock(code):
            return None

        price = data.get("price")
        if price is None:
            self.logger.debug(f"过滤空价格: {code}")
            return None
        price = float(price)

        if not self.is_valid_price(price):
            self.logger.debug(f"过滤无效价格: {code}, price={price}")
            return None

        volume = data.get("volume")
        volume = int(volume) if volume is not None else 0
        if not self.is_valid_volume(volume):
            self.logger.debug(f"过滤无效成交量: {code}, volume={volume}")
            return None

        return data


class BlockNameMapper:
    """板块名称映射器 - 中文名称转通达信板块代码"""

    def __init__(self, tdx_dir: str = r"D:\new_tdx64\T0002"):
        self.tdx_dir = tdx_dir
        self.hq_cache_dir = os.path.join(tdx_dir, "hq_cache")
        self.block_dir = os.path.join(tdx_dir, "blocknew")
        self.block_code_to_name = {}
        self.block_name_to_code = {}
        self.stock_to_blocks = {}
        self.blocks_to_stocks = {}
        self.alias_to_block = {
            "持仓": "CC",
            "策略自选": "策略自选",
            "绿色电力": "GN_绿色电力",
            "储能": "GN_储能",
            "风电": "GN_风电",
            "光伏": "GN_光伏",
            "虚拟电厂": "GN_虚拟电厂",
            "半导体": "ZS_半导体50",
            "前高异动": "QGYD",
            "放量回调": "FLHD",
            "天量预警": "TLYJ",
        }
        self._loaded = False
        self._api_get_block_stocks = None
        self.logger = logging.getLogger(__name__ + ".BlockNameMapper")

    def set_api_provider(self, api_get_block_stocks_func):
        """设置API获取板块成分股的函数"""
        self._api_get_block_stocks = api_get_block_stocks_func

    def load(self) -> bool:
        """加载板块数据"""
        if self._loaded:
            return True

        try:
            self._load_infoharbor_block()
            self._load_system_blocks_from_dat()
            self._load_custom_blocks()
            self._rebuild_blocks_to_stocks()
            self._loaded = True
            self.logger.info(f"板块名称映射加载完成: {len(self.block_code_to_name)} 个系统板块")
            return True
        except Exception as e:
            self.logger.error(f"加载板块名称映射失败: {e}")
            return False

    def _load_infoharbor_block(self):
        """加载系统板块"""
        infoharbor_file = os.path.join(self.hq_cache_dir, "infoharbor_block.dat")
        if not os.path.exists(infoharbor_file):
            self.logger.warning(f"infoharbor_block.dat 不存在")
            return

        import re
        with open(infoharbor_file, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                if line.startswith('#GN_'):
                    parts = line.split(',')
                    if len(parts) >= 3:
                        block_name = parts[0][4:]
                        block_code = f"GN{parts[2][2:]}"
                        self.block_code_to_name[block_code] = block_name
                        self.block_name_to_code[block_name] = block_code

    def _load_system_blocks_from_dat(self):
        """从 block.dat 加载系统板块成分股"""
        block_dat = os.path.join(self.block_dir, "block.dat")
        if not os.path.exists(block_dat):
            self.logger.warning(f"block.dat 不存在，无法加载系统板块")
            return

        try:
            import struct
            with open(block_dat, 'rb') as f:
                data = f.read()

            offset = 0
            while offset + 348 <= len(data):
                block_name_bytes = data[offset:offset+128]
                block_name = block_name_bytes.decode('gbk', errors='ignore').rstrip('\x00').strip()

                block_file_bytes = data[offset+128:offset+328]
                block_file = block_file_bytes.decode('gbk', errors='ignore').rstrip('\x00').strip()

                block_type = struct.unpack('I', data[offset+328:offset+332])[0]

                offset += 348

                if not block_name or not block_file:
                    continue

                if block_type != 1:
                    continue

                blk_path = os.path.join(self.block_dir, block_file)
                if not os.path.exists(blk_path):
                    continue

                try:
                    with open(blk_path, 'rb') as bf:
                        blk_data = bf.read()

                    pos = 0
                    while pos + 40 <= len(blk_data):
                        code_bytes = blk_data[pos:pos+40]
                        code = code_bytes.decode('gbk', errors='ignore').rstrip('\x00').strip()

                        if code and len(code) >= 6:
                            stock_code = code[:6]
                            if stock_code.startswith('6'):
                                market = 'SH'
                            else:
                                market = 'SZ'
                            full_code = f"{stock_code}.{market}"

                            if block_name not in self.stock_to_blocks:
                                self.stock_to_blocks[block_name] = []
                            if full_code not in self.stock_to_blocks[block_name]:
                                self.stock_to_blocks[block_name].append(full_code)

                            if full_code not in self.stock_to_blocks:
                                self.stock_to_blocks[full_code] = []
                            if block_name not in self.stock_to_blocks[full_code]:
                                self.stock_to_blocks[full_code].append(block_name)

                        pos += 40
                except Exception as e:
                    self.logger.warning(f"加载系统板块 {block_name} 失败: {e}")
        except Exception as e:
            self.logger.error(f"解析 block.dat 失败: {e}")

    def _load_custom_blocks(self):
        """加载自定义板块"""
        if not os.path.exists(self.block_dir):
            self.logger.warning(f"blocknew 目录不存在")
            return

        for filename in os.listdir(self.block_dir):
            if filename.endswith('.blk'):
                block_name = filename[:-4]
                self.block_name_to_code[block_name] = block_name

                block_path = os.path.join(self.block_dir, filename)
                try:
                    with open(block_path, 'r', encoding='gbk', errors='ignore') as f:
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
                        if block_name not in self.stock_to_blocks:
                            self.stock_to_blocks[block_name] = []
                        if full_code not in self.stock_to_blocks[block_name]:
                            self.stock_to_blocks[block_name].append(full_code)
                except Exception as e:
                    self.logger.warning(f"加载自定义板块 {block_name} 失败: {e}")

    def _normalize_code(self, code: str) -> str:
        """标准化股票代码"""
        if '.' in code:
            return code

        code_upper = code.upper().strip()

        if len(code_upper) > 6:
            code_upper = code_upper[:6]

        code_upper = code_upper.zfill(6)

        if code_upper.startswith('6'):
            return f"{code_upper}.SH"
        elif code_upper.startswith(('0', '3')):
            return f"{code_upper}.SZ"

        return code

    def get_block_name(self, block_code: str) -> Optional[str]:
        """根据板块代码获取板块名称"""
        return self.block_code_to_name.get(block_code)

    def get_block_code(self, block_name: str) -> Optional[str]:
        """根据板块名称获取板块代码"""
        if block_name in self.block_name_to_code:
            return self.block_name_to_code[block_name]
        if block_name in self.block_code_to_name:
            return block_name
        return None

    def resolve_block_expression(self, expression: str) -> List[str]:
        """解析板块表达式，支持 OR/AND 逻辑

        支持格式：
        - 单个板块："策略自选"
        - OR逻辑："储能 或 风电"
        - AND逻辑："储能 且 风电"
        - 组合："(储能 或 风电) 且 绿色电力"

        Returns:
            如果是AND逻辑，返回交集股票代码列表
            如果是OR逻辑，返回并集股票代码列表
        """
        expression = expression.strip()
        self.logger.info(f"解析板块表达式: {expression}")

        if not expression:
            return []

        tokens = self._tokenize(expression)
        if not tokens:
            return []

        result = self._evaluate_or(tokens)
        return result

    def _tokenize(self, expression: str) -> List[str]:
        """分词"""
        expression = expression.replace('　', ' ')
        expression = expression.replace(' and ', ' 且 ')
        expression = expression.replace(' AND ', ' 且 ')
        expression = expression.replace(' or ', ' 或 ')
        expression = expression.replace(' OR ', ' 或 ')
        tokens = []
        current = ""
        paren_depth = 0

        for char in expression:
            if char in ('(', ')'):
                if current.strip():
                    tokens.append(current.strip())
                    current = ""
                tokens.append(char)
                paren_depth += 1 if char == '(' else -1
            elif char in ('或', '且') and paren_depth == 0:
                if current.strip():
                    tokens.append(current.strip())
                    current = ""
                tokens.append('或' if char == '或' else '且')
            else:
                current += char

        if current.strip():
            tokens.append(current.strip())

        return tokens

    def _evaluate_or(self, tokens: List[str]) -> List[str]:
        """解析 OR 逻辑"""
        if not tokens:
            return []

        parts = []
        current = []
        paren_depth = 0

        for token in tokens:
            if token == '(':
                current.append(token)
                paren_depth += 1
            elif token == ')':
                current.append(token)
                paren_depth -= 1
            elif token == '或' and paren_depth == 0:
                parts.append(current)
                current = []
            else:
                current.append(token)

        if current:
            parts.append(current)

        result = set()
        for part in parts:
            stocks = self._evaluate_and(part)
            result.update(stocks)

        return list(result)

    def _evaluate_and(self, tokens: List[str]) -> List[str]:
        """解析 AND 逻辑"""
        if not tokens:
            return []

        result = None
        current = []
        paren_depth = 0

        for token in tokens:
            if token == '(':
                current.append(token)
                paren_depth += 1
            elif token == ')':
                current.append(token)
                paren_depth -= 1
            elif token == '且' and paren_depth == 0:
                if current:
                    stocks = self._get_block_stocks(current)
                    if result is None:
                        result = set(stocks)
                    else:
                        result.intersection_update(stocks)
                    current = []
            else:
                current.append(token)

        if current:
            stocks = self._get_block_stocks(current)
            if result is None:
                result = set(stocks)
            else:
                result.intersection_update(stocks)

        return list(result) if result else []

    def _get_block_stocks(self, block_names: List[str]) -> List[str]:
        """获取指定板块名称对应的股票代码"""
        stocks = set()

        for name in block_names:
            if name in ('(', ')', '或', '且'):
                continue

            if name in self.alias_to_block:
                name = self.alias_to_block[name]

            if self._api_get_block_stocks:
                api_stocks = self._api_get_block_stocks(name)
                if not api_stocks:
                    api_stocks = self._api_get_block_stocks(f"GN_{name}")
                if api_stocks:
                    stocks.update(api_stocks)
                    continue

            block_code = self.get_block_code(name)

            if block_code and hasattr(self, 'blocks_to_stocks') and block_code in self.blocks_to_stocks:
                stocks.update(self.blocks_to_stocks[block_code])

            if name in self.stock_to_blocks:
                stocks.update(self.stock_to_blocks[name])

            if hasattr(self, 'blocks_to_stocks') and name in self.blocks_to_stocks:
                stocks.update(self.blocks_to_stocks[name])

        return list(stocks)

    def set_stock_blocks(self, api_stock_blocks: Dict[str, List[str]]):
        """合并股票到板块的映射，并构建反向映射（板块到股票）"""
        for stock, blocks in api_stock_blocks.items():
            if stock not in self.stock_to_blocks:
                self.stock_to_blocks[stock] = []
            for block in blocks:
                if block not in self.stock_to_blocks[stock]:
                    self.stock_to_blocks[stock].append(block)

        self._rebuild_blocks_to_stocks()

    def _rebuild_blocks_to_stocks(self):
        """从stock_to_blocks构建反向映射"""
        self.blocks_to_stocks = {}

        for stock, blocks in self.stock_to_blocks.items():
            if isinstance(blocks, list):
                for block in blocks:
                    if block not in self.blocks_to_stocks:
                        self.blocks_to_stocks[block] = []
                    if stock not in self.blocks_to_stocks[block]:
                        self.blocks_to_stocks[block].append(stock)


class BlockMonitor:
    """板块监控器"""

    def __init__(self):
        self.block_stocks = {}
        self.last_prices = {}
        self.avg_volumes = {}
        self.logger = logging.getLogger(__name__ + ".BlockMonitor")

    def load_blocks_from_file(self, file_path: str) -> Dict[str, List[str]]:
        """从文件加载板块股票列表"""
        try:
            if not os.path.exists(file_path):
                self.logger.warning(f"板块文件不存在: {file_path}")
                return {}

            block_stocks = {}
            current_block = None

            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    if line.startswith('[') and line.endswith(']'):
                        current_block = line[1:-1]
                        block_stocks[current_block] = []
                    elif current_block and line:
                        block_stocks[current_block].append(line)

            self.block_stocks = block_stocks
            self.logger.info(f"已加载 {len(block_stocks)} 个板块")
            return block_stocks

        except Exception as e:
            self.logger.error(f"加载板块文件失败: {e}")
            return {}

    def load_blocks_from_json(self, config_path: str) -> bool:
        """从 JSON 配置文件加载板块"""
        try:
            if not os.path.exists(config_path):
                self.logger.warning(f"板块配置文件不存在: {config_path}")
                return False

            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            blocks = config.get("blocks", {})
            for block_name, stocks in blocks.items():
                if isinstance(stocks, list):
                    self.block_stocks[block_name] = stocks

            self.logger.info(f"已从JSON加载 {len(self.block_stocks)} 个板块")
            return True

        except Exception as e:
            self.logger.error(f"加载板块配置失败: {e}")
            return False

    def get_all_monitored_stocks(self) -> set:
        """获取所有监控股票（去重）"""
        result = set()
        for stocks in self.block_stocks.values():
            result.update(stocks)
        return result

    def add_stock_to_block(self, block_name: str, stock_code: str):
        """添加股票到板块"""
        if block_name not in self.block_stocks:
            self.block_stocks[block_name] = []
        if stock_code not in self.block_stocks[block_name]:
            self.block_stocks[block_name].append(stock_code)

    def remove_stock_from_block(self, block_name: str, stock_code: str):
        """从板块移除股票"""
        if block_name in self.block_stocks:
            if stock_code in self.block_stocks[block_name]:
                self.block_stocks[block_name].remove(stock_code)

    def get_block_stocks(self, block_name: str) -> List[str]:
        """获取板块内的股票列表"""
        return self.block_stocks.get(block_name, [])

    def get_union_blocks(self, block_names: List[str]) -> List[str]:
        """获取多个板块的并集"""
        result = set()
        for name in block_names:
            result.update(self.block_stocks.get(name, []))
        return list(result)

    def get_intersection_blocks(self, block_names: List[str]) -> List[str]:
        """获取多个板块的交集"""
        if not block_names:
            return []
        result = set(self.block_stocks.get(block_names[0], []))
        for name in block_names[1:]:
            result.intersection_update(self.block_stocks.get(name, []))
        return list(result)

    def update_price(self, stock_code: str, price: float):
        """更新股票价格"""
        self.last_prices[stock_code] = price

    def update_volume(self, stock_code: str, volume: int):
        """更新成交量并计算均值"""
        if stock_code not in self.avg_volumes:
            self.avg_volumes[stock_code] = []
        self.avg_volumes[stock_code].append(volume)
        if len(self.avg_volumes[stock_code]) > 60:
            self.avg_volumes[stock_code] = self.avg_volumes[stock_code][-60:]

    def get_avg_volume(self, stock_code: str) -> float:
        """获取平均成交量"""
        volumes = self.avg_volumes.get(stock_code, [])
        return sum(volumes) / len(volumes) if volumes else 0


class DataCalculator:
    """数据计算器"""

    def __init__(self):
        self.last_data = {}
        self.logger = logging.getLogger(__name__ + ".DataCalculator")

    def calculate_delta(self, stock_code: str, current_data: Dict[str, Any]) -> Dict[str, Any]:
        """计算增量数据"""
        result = {
            "code": stock_code,
            "timestamp": current_data.get("timestamp", datetime.now())
        }

        if stock_code in self.last_data:
            last = self.last_data[stock_code]

            result["volume_delta"] = current_data.get("volume", 0) - last.get("volume", 0)
            result["amount_delta"] = current_data.get("amount", 0) - last.get("amount", 0)

            last_price = last.get("price", 0)
            current_price = current_data.get("price", 0)
            if last_price > 0:
                result["price_change_rate"] = (current_price - last_price) / last_price * 100
            else:
                result["price_change_rate"] = 0
        else:
            result["volume_delta"] = current_data.get("volume", 0)
            result["amount_delta"] = current_data.get("amount", 0)
            result["price_change_rate"] = 0

        self.last_data[stock_code] = current_data.copy()
        return result

    def calculate_volume_ratio(self, stock_code: str, current_volume: int) -> float:
        """计算量比"""
        if stock_code in self.last_data:
            avg_vol = self.last_data[stock_code].get("avg_volume", 0)
            if avg_vol > 0:
                return current_volume / avg_vol
        return 1.0

    def update_avg_volume(self, stock_code: str, volume: int):
        """更新平均成交量"""
        if stock_code not in self.last_data:
            self.last_data[stock_code] = {}
        if "volume_history" not in self.last_data[stock_code]:
            self.last_data[stock_code]["volume_history"] = []
        self.last_data[stock_code]["volume_history"].append(volume)
        if len(self.last_data[stock_code]["volume_history"]) > 60:
            self.last_data[stock_code]["volume_history"] = self.last_data[stock_code]["volume_history"][-60:]
        volumes = self.last_data[stock_code]["volume_history"]
        self.last_data[stock_code]["avg_volume"] = sum(volumes) / len(volumes) if volumes else 0


class ConfigHotReload:
    """配置热加载器"""

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.config = {}
        self.last_modified = 0
        self.logger = logging.getLogger(__name__ + ".ConfigHotReload")
        self.callbacks = []

    def load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_path):
                self.logger.warning(f"配置文件不存在: {self.config_path}")
                return {}

            current_mtime = os.path.getmtime(self.config_path)
            if current_mtime > self.last_modified:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                self.last_modified = current_mtime
                self.logger.info(f"配置已热加载: {self.config_path}")
                self._notify_callbacks()

            return self.config

        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return self.config

    def register_callback(self, callback: Callable):
        """注册配置变更回调"""
        self.callbacks.append(callback)

    def _notify_callbacks(self):
        """通知配置变更"""
        for callback in self.callbacks:
            try:
                callback(self.config)
            except Exception as e:
                self.logger.error(f"配置变更回调失败: {e}")

    def check_reload(self) -> bool:
        """检查是否需要重新加载"""
        if not os.path.exists(self.config_path):
            return False
        current_mtime = os.path.getmtime(self.config_path)
        if current_mtime > self.last_modified:
            self.load_config()
            return True
        return False


# ==================== 内存共享客户端 ====================
class ConsumerDataSource:
    """ConsumerAPI 数据源（伪L2逐笔版）"""

    def __init__(self):
        self.api = None
        self.connected = False
        self.callbacks = {}
        self.reading_thread = None
        self.running = False
        self.stock_blocks = {}
        self._subscribe_stocks = set()
        self._last_snapshots = {}
        self.logger = logging.getLogger(__name__ + ".ConsumerDataSource")
        self.logger.info("初始化ConsumerAPI数据源（伪L2逐笔）")

    def set_subscribe_stocks(self, stocks: set):
        """设置订阅股票列表"""
        self._subscribe_stocks = stocks

    def connect(self) -> bool:
        """连接到数据服务器"""
        try:
            self.api = get_consumer_api()
            if not self.api:
                self.logger.error("无法连接数据服务器")
                return False

            self.connected = True
            self.logger.info("已连接到数据服务器")
            return True

        except Exception as e:
            self.logger.error(f"连接数据服务器失败: {e}")
            return False

    def register_callback(self, data_type: str, callback: Callable):
        """注册数据回调"""
        self.callbacks[data_type] = callback
        self.logger.info(f"注册 {data_type} 回调")

    def start_reading_loop(self, interval: float = 0.1):
        """启动读取循环"""
        if self.reading_thread and self.reading_thread.is_alive():
            return

        self.running = True
        self.reading_thread = threading.Thread(
            target=self._reading_loop,
            args=(interval,),
            daemon=True
        )
        self.reading_thread.start()
        self.logger.info("启动数据读取循环")

    def _reading_loop(self, interval: float):
        """读取循环"""
        consecutive_errors = 0
        max_consecutive_errors = 10

        while self.running and self.connected:
            try:
                self._read_and_process_data()
                consecutive_errors = 0
                time.sleep(interval)
            except FileNotFoundError as e:
                consecutive_errors += 1
                if consecutive_errors <= 3:
                    self.logger.warning(f"共享文件不存在，等待重试... ({consecutive_errors}/{max_consecutive_errors})")
                if consecutive_errors >= max_consecutive_errors:
                    self.logger.error(f"共享文件连续不存在超过{max_consecutive_errors}次，暂停读取")
                    time.sleep(5)
                else:
                    time.sleep(1)
            except Exception as e:
                consecutive_errors += 1
                self.logger.error(f"读取循环错误 ({consecutive_errors}/{max_consecutive_errors}): {e}")
                if consecutive_errors >= max_consecutive_errors:
                    self.logger.error("连续错误过多，暂停读取5秒")
                    time.sleep(5)
                else:
                    time.sleep(1)

    def _read_and_process_data(self):
        """读取并处理数据"""
        if not self.api or not self.connected:
            return

        try:
            if not self.callbacks:
                return

            stocks = list(self._subscribe_stocks) if self._subscribe_stocks else None
            if not stocks:
                return

            if "stock_realtime" in self.callbacks:
                quotes = self.api.get_batch_quotes(stocks)
                for code, quote in quotes.items():
                    if quote:
                        self._update_stock_blocks(code, quote.get('blocks', []))

                        last_snap = self._last_snapshots.get(code)
                        current_amount = quote.get("amount", 0) or 0
                        current_volume = quote.get("volume", 0) or 0
                        current_time = quote.get("timestamp") or time.time()

                        if last_snap:
                            amount_delta = current_amount - last_snap.get("amount", 0)
                            volume_delta = current_volume - last_snap.get("volume", 0)

                            if amount_delta >= 5000000 or volume_delta >= 10000:
                                tick_data = {
                                    "type": "tick_delta",
                                    "data": {
                                        "code": quote.get("code"),
                                        "name": quote.get("name"),
                                        "price": quote.get("last_price"),
                                        "amount_delta": amount_delta,
                                        "volume_delta": volume_delta,
                                        "amount": current_amount,
                                        "volume": current_volume,
                                        "direction": 1,
                                        "time": current_time,
                                        "blocks": quote.get("blocks", [])
                                    }
                                }
                                callback = self.callbacks["stock_realtime"]
                                callback(tick_data)

                        self._last_snapshots[code] = {
                            "amount": current_amount,
                            "volume": current_volume,
                            "time": current_time
                        }

        except Exception as e:
            self.logger.error(f"读取数据处理错误: {e}")

    def _update_stock_blocks(self, code: str, blocks: List[str]):
        """更新股票所属板块"""
        if blocks:
            self.stock_blocks[code] = blocks

    def get_stock_blocks(self, code: str) -> List[str]:
        """获取股票所属板块"""
        return self.stock_blocks.get(code, [])

    def get_all_blocks(self) -> Dict[str, List[str]]:
        """获取所有股票的板块映射"""
        return self.stock_blocks.copy()

    def get_block_stocks(self, block_name: str) -> List[str]:
        """通过API获取板块成分股"""
        if self.api:
            return self.api.get_block_stocks(block_name)
        return []

    def disconnect(self):
        """断开连接"""
        self.running = False
        self.connected = False

        if self.reading_thread:
            self.reading_thread.join(timeout=2)

        self.logger.info("ConsumerAPI数据源已断开")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "connected": self.connected,
            "running": self.running,
            "callbacks_registered": len(self.callbacks),
            "stocks_tracked": len(self.stock_blocks)
        }


# ==================== 文件共享数据源 ====================
class SharedStorageDataSource:
    """基于 shared_storage.py 的数据源"""

    def __init__(self):
        self.storage = None
        self.connected = False
        self.callbacks = {}
        self.reading_thread = None
        self.running = False
        self.stock_blocks = {}
        self._subscribe_stocks = set()
        self._last_snapshots = {}
        self._block_loader = None
        self._last_file_check = 0
        self.logger = logging.getLogger(__name__ + ".SharedStorageDataSource")
        self.logger.info("初始化SharedStorage数据源")

    def set_subscribe_stocks(self, stocks: set):
        """设置订阅股票列表"""
        self._subscribe_stocks = stocks

    def connect(self) -> bool:
        """连接到数据服务器"""
        try:
            self.storage = get_shared_storage()
            if not self.storage:
                self.logger.error("无法获取SharedStorage实例")
                return False

            self._load_block_data()
            self.connected = True
            self.logger.info("已连接到SharedStorage")
            return True

        except Exception as e:
            self.logger.error(f"连接SharedStorage失败: {e}")
            return False

    def _load_block_data(self):
        """加载本地板块数据"""
        try:
            from tdx_unified_server_with_consumer import BlockLoader
            self._block_loader = BlockLoader()
            self._block_loader.load()
            block_count = len(self._block_loader._block_to_stocks) if hasattr(self._block_loader, '_block_to_stocks') else 0
            self.logger.info(f"板块数据加载完成: {block_count} 个板块")
        except Exception as e:
            self.logger.warning(f"加载板块数据失败: {e}")
            self._block_loader = None

    def get_block_stocks(self, block_name: str) -> List[str]:
        """通过本地板块数据获取成分股"""
        if self._block_loader:
            return self._block_loader.get_block_stocks(block_name)
        return []

    def register_callback(self, data_type: str, callback: Callable):
        """注册数据回调"""
        self.callbacks[data_type] = callback
        self.logger.info(f"注册 {data_type} 回调")

    def start_reading_loop(self, interval: float = 0.5):
        """启动读取循环"""
        if self.reading_thread and self.reading_thread.is_alive():
            return

        self.running = True
        self.reading_thread = threading.Thread(
            target=self._reading_loop,
            args=(interval,),
            daemon=True
        )
        self.reading_thread.start()
        self.logger.info("启动数据读取循环")

    def _reading_loop(self, interval: float):
        """读取循环"""
        while self.running and self.connected:
            try:
                self._read_and_process_data()
                time.sleep(interval)
            except Exception as e:
                self.logger.error(f"读取循环错误: {e}")
                time.sleep(1)

    def _read_and_process_data(self):
        """读取并处理数据"""
        if not self.storage or not self.connected:
            return

        try:
            if not self.callbacks:
                return

            if "stock_realtime" not in self.callbacks:
                return

            snapshots = self.storage.get_snapshots()
            is_first_run = not self._last_snapshots

            for code in self._subscribe_stocks:
                if code in snapshots:
                    snap = snapshots[code]
                    if is_first_run or self._is_updated(code, snap):
                        last_snap = self._last_snapshots.get(code)
                        current_amount = snap.get("amount", 0) or 0
                        current_volume = snap.get("volume", 0) or 0
                        current_time = snap.get("timestamp") or time.time()

                        if last_snap:
                            amount_delta = current_amount - last_snap.get("amount", 0)
                            volume_delta = current_volume - last_snap.get("volume", 0)

                            if amount_delta >= 5000000 or volume_delta >= 10000:
                                tick_data = {
                                    "type": "tick_delta",
                                    "data": {
                                        "code": snap.get("code"),
                                        "name": snap.get("name"),
                                        "price": snap.get("last_price"),
                                        "amount_delta": amount_delta,
                                        "volume_delta": volume_delta,
                                        "amount": current_amount,
                                        "volume": current_volume,
                                        "direction": 1,
                                        "time": current_time,
                                        "blocks": []
                                    }
                                }
                                callback = self.callbacks["stock_realtime"]
                                callback(tick_data)

                        self._last_snapshots[code] = {
                            "amount": current_amount,
                            "volume": current_volume,
                            "time": current_time
                        }

        except Exception as e:
            self.logger.error(f"读取数据处理错误: {e}")

    def _is_updated(self, code: str, snap: Dict) -> bool:
        """检查快照是否更新"""
        last = self._last_snapshots.get(code)
        if not last:
            return True
        return last.get("timestamp") != snap.get("timestamp")

    def get_stock_blocks(self, code: str) -> List[str]:
        """获取股票所属板块"""
        return self.stock_blocks.get(code, [])

    def get_all_blocks(self) -> Dict[str, List[str]]:
        """获取所有股票的板块映射"""
        return self.stock_blocks.copy()

    def disconnect(self):
        """断开连接"""
        self.running = False
        self.connected = False

        if self.reading_thread:
            self.reading_thread.join(timeout=2)

        self.logger.info("SharedStorage数据源已断开")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "connected": self.connected,
            "running": self.running,
            "callbacks_registered": len(self.callbacks),
            "stocks_tracked": len(self._subscribe_stocks)
        }


# ==================== 通知服务 ====================
class TQSignalGenerator:
    """通达信TQ信号生成器"""

    def __init__(self, output_dir: str = "data/tq_signals"):
        self.output_dir = output_dir
        self.csv_file = os.path.join(output_dir, "tq_signals.csv")
        self.txt_file = os.path.join(output_dir, "tq_signals.txt")
        self.csv_buffer = []
        self.csv_buffer_size = 10
        self.csv_lock = threading.Lock()

        os.makedirs(output_dir, exist_ok=True)

        self.logger = logging.getLogger(__name__ + ".TQSignalGenerator")

    def save_to_csv(self, signal: StrategySignal) -> bool:
        """保存为CSV格式（通达信推荐格式）"""
        try:
            with self.csv_lock:
                self.csv_buffer.append(signal)
                if len(self.csv_buffer) >= self.csv_buffer_size:
                    return self._flush_csv_buffer()
            return True

        except Exception as e:
            self.logger.error(f"保存CSV信号失败: {e}")
            return False

    def _flush_csv_buffer(self) -> bool:
        """刷新CSV缓冲区到文件"""
        if not self.csv_buffer:
            return True

        try:
            file_exists = os.path.exists(self.csv_file)

            with open(self.csv_file, 'a', newline='', encoding='gbk') as f:
                writer = csv.writer(f)

                if not file_exists:
                    writer.writerow([
                        "信号ID", "信号类型", "股票代码", "股票名称", "预警类型",
                        "价格", "成交量", "成交额(万元)", "触发时间", "更新时间", "状态"
                    ])

                for signal in self.csv_buffer:
                    writer.writerow([
                        signal.signal_id,
                        signal.signal_type,
                        signal.stock_code,
                        signal.stock_name,
                        signal.alert_type.value,
                        f"{signal.price:.2f}",
                        f"{signal.volume}",
                        f"{signal.amount/10000:.2f}",
                        signal.trigger_time.strftime("%Y-%m-%d %H:%M:%S"),
                        signal.update_time.strftime("%Y-%m-%d %H:%M:%S"),
                        signal.status
                    ])

            self.logger.debug(f"CSV缓冲区已刷新: {len(self.csv_buffer)} 条")
            self.csv_buffer.clear()
            return True

        except Exception as e:
            self.logger.error(f"刷新CSV缓冲区失败: {e}")
            return False
    
    def save_to_txt(self, signal: StrategySignal) -> bool:
        """保存为TXT格式（备用格式）"""
        try:
            direction_str = "买入" if signal.direction == Direction.BUY else "卖出"
            txt_content = (
                f"【大单{signal.alert_type.value}】\n"
                f"信号ID: {signal.signal_id}\n"
                f"股票代码: {signal.stock_code}\n"
                f"股票名称: {signal.stock_name}\n"
                f"信号类型: {signal.signal_type} ({direction_str})\n"
                f"预警类型: {signal.alert_type.value}\n"
                f"价格: {signal.price:.2f} 元\n"
                f"成交量: {signal.volume} 股\n"
                f"成交额: {signal.amount/10000:.2f} 万元\n"
                f"触发时间: {signal.trigger_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"更新时间: {signal.update_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"状态: {signal.status}\n"
                f"{'='*50}\n"
            )

            with open(self.txt_file, 'a', encoding='utf-8') as f:
                f.write(txt_content)

            self.logger.debug(f"TXT信号已保存: {signal.stock_code}")
            return True

        except Exception as e:
            self.logger.error(f"保存TXT信号失败: {e}")
            return False


class FeishuNotifier:
    """飞书通知器"""
    
    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or "https://open.feishu.cn/open-apis/bot/v2/hook/51ae198e-c503-47d4-8c9d-6c10ecc38cd1"
        self.session = requests.Session()
        self.sent_count = 0
        self.error_count = 0

        self.logger = logging.getLogger(__name__ + ".FeishuNotifier")
        self.logger.info(f"飞书通知器初始化，Webhook: {self.webhook_url[:50]}...")
    
    async def send_alert(self, signal: StrategySignal) -> bool:
        """发送飞书预警"""
        if not self.webhook_url:
            self.logger.warning("飞书Webhook URL未配置")
            return False

        try:
            direction = signal.direction if signal.direction else Direction.BUY
            order_type = "买入" if direction == Direction.BUY else "卖出"

            stock_display = f"{signal.stock_name} ({signal.stock_code})" if signal.stock_name and signal.stock_name != f"股票{signal.stock_code.replace('.SZ','').replace('.SH','')}" else signal.stock_code
            message = {
                "msg_type": "text",
                "content": {
                    "text": f"""【大单预警】{order_type}
股票: {stock_display}
价格: {signal.price:.2f} 元
成交额: {signal.amount/10000:.2f} 万元
时间: {signal.trigger_time.strftime('%Y-%m-%d %H:%M:%S')}"""
                }
            }

            response = self.session.post(self.webhook_url, json=message, timeout=10)
            response_data = response.json()

            if response_data.get('code') == 0:
                self.sent_count += 1
                self.logger.info(f"飞书通知发送成功: {signal.stock_code}")
                return True
            else:
                self.error_count += 1
                self.logger.error(f"飞书通知发送失败: {response_data.get('msg')}")
                return False
            
        except Exception as e:
            self.error_count += 1
            self.logger.error(f"发送飞书通知失败: {e}")
            return False
    
    async def close(self):
        """关闭HTTP客户端"""
        self.logger.info("飞书通知器已关闭")


class TdxNotifier:
    """通达信TQ策略信号通知器（写入TQ标准CSV格式文件）"""

    def __init__(self, strategy_name: str = "大单预警", output_dir: str = "data/tq_signals"):
        self.strategy_name = strategy_name
        self.output_dir = output_dir
        self.csv_file = os.path.join(output_dir, "tq_signals.csv")
        self.csv_lock = threading.Lock()
        os.makedirs(output_dir, exist_ok=True)
        self.logger = logging.getLogger(__name__ + ".TdxNotifier")

    def _write_signal_csv(self, signal: StrategySignal) -> bool:
        """写入信号到TQ标准CSV格式文件

        CSV格式：time,strategy,type,content,is_processed
        - time: 信号时间（YYYY-MM-DD HH:MM:SS）
        - strategy: 策略名称
        - type: 消息类型（INFO/WARNING/ERROR/SIGNAL）
        - content: 信号内容
        - is_processed: 是否已被TQ读取（False=未处理，True=已处理）
        """
        try:
            with self.csv_lock:
                file_exists = os.path.exists(self.csv_file)

                with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)

                    if not file_exists:
                        writer.writerow(['time', 'strategy', 'type', 'content', 'is_processed', 'stock_code'])

                    direction = signal.direction if signal.direction else Direction.BUY
                    order_type = "买入" if direction == Direction.BUY else "卖出"

                    content = (
                        f"{signal.stock_code} {order_type}\n"
                        f"价格: {signal.price:.2f}元\n"
                        f"成交额: {signal.amount/10000:.2f}万元\n"
                        f"SAR预警"
                    )
                    content = content.replace('\n', '<NEWLINE>')

                    writer.writerow([
                        signal.trigger_time.strftime("%Y-%m-%d %H:%M:%S"),
                        self.strategy_name,
                        "SIGNAL",
                        content,
                        "False",
                        signal.stock_code
                    ])

            self.logger.info(f"TQ信号已写入CSV: {signal.stock_code}")
            return True

        except Exception as e:
            self.logger.error(f"写入TQ信号CSV失败: {e}")
            return False

    async def send_alert(self, signal: StrategySignal) -> bool:
        """发送预警到通达信（写入TQ标准CSV文件）"""
        try:
            return self._write_signal_csv(signal)

        except Exception as e:
            self.logger.error(f"TQ信号发送异常: {e}")
            return False

    async def close(self):
        """关闭"""
        pass


class NotificationService:
    """通知服务"""

    def __init__(self, block_loader=None):
        self.tdx_enabled = True
        self.feishu_enabled = True
        self.tdx_notifier = TdxNotifier()
        self.feishu_notifier = FeishuNotifier()
        self.sent_count = 0
        self.error_count = 0
        self.last_sent_time = None
        self._block_loader = block_loader

        self.logger = logging.getLogger(__name__ + ".NotificationService")

    def set_block_loader(self, block_loader):
        """设置板块加载器用于获取股票名称"""
        self._block_loader = block_loader

    async def send_notification(self, signal: StrategySignal) -> bool:
        """发送通知"""
        success = True

        if self._block_loader and signal.stock_name in (signal.stock_code, "", None, f"股票{signal.stock_code.replace('.SZ','').replace('.SH','')}"):
            real_name = self._block_loader.get_stock_name(signal.stock_code)
            if real_name and real_name != f"股票{signal.stock_code.replace('.SZ','').replace('.SH','')}":
                signal.stock_name = real_name
                self.logger.info(f"修正股票名称: {signal.stock_code} -> {signal.stock_name}")

        try:
            # 发送通达信TQ信号
            if self.tdx_enabled:
                if not await self.tdx_notifier.send_alert(signal):
                    success = False
                    self.logger.warning(f"通达信TQ信号发送失败: {signal.stock_code}")

            # 发送飞书通知
            if self.feishu_enabled:
                if not await self.feishu_notifier.send_alert(signal):
                    success = False
                    self.logger.warning(f"飞书通知发送失败: {signal.stock_code}")
            
            if success:
                self.sent_count += 1
                self.last_sent_time = datetime.now()
                self.logger.info(f"通知发送完成: {signal.stock_code}")
            else:
                self.error_count += 1
            
            return success
            
        except Exception as e:
            self.error_count += 1
            self.logger.error(f"发送通知失败: {e}")
            return False
    
    async def start(self):
        """启动服务"""
        self.logger.info("通知服务启动中...")
        # HTTP客户端已初始化
        self.logger.info("通知服务已启动")
    
    async def stop(self):
        """停止服务"""
        await self.close()
        self.logger.info("通知服务已停止")
    
    async def close(self):
        """关闭服务"""
        await self.tdx_notifier.close()
        await self.feishu_notifier.close()
        self.logger.info("通知服务已关闭")
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return {
            "status": "healthy",
            "tdx_enabled": self.tdx_enabled,
            "feishu_enabled": self.feishu_enabled,
            "sent_count": self.sent_count,
            "error_count": self.error_count,
            "last_sent_time": self.last_sent_time.isoformat() if self.last_sent_time else None
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "tdx_enabled": self.tdx_enabled,
            "feishu_enabled": self.feishu_enabled,
            "notifications_sent": self.sent_count,
            "errors": self.error_count
        }


# ==================== 预警引擎 ====================
class AlertEngine:
    """预警引擎"""

    def __init__(self):
        self.big_order_amount_threshold = 5000000
        self.big_order_volume_threshold = 10000
        self.cooldown_seconds = 300
        self.notification_service = None
        self.alerts_generated = 0
        self.last_alert_time = None
        self.cooldown_tracker = {}
        self.logger = logging.getLogger(__name__ + ".AlertEngine")
        self.open_ignore_seconds = 180
        self.open_ignore_start = None

    def set_thresholds(self, big_order_amount: float, big_order_volume: float = 10000):
        """设置大单金额和成交量阈值"""
        self.big_order_amount_threshold = big_order_amount
        self.big_order_volume_threshold = big_order_volume
        self.logger.info(f"设置大单阈值: 金额>{big_order_amount:,}元, 成交量>{big_order_volume:,}股")

    def connect_notification_service(self, notification_service: NotificationService):
        """连接通知服务"""
        self.notification_service = notification_service
        self.logger.info("预警引擎已连接通知服务")

    def _is_in_cooldown(self, stock_code: str) -> bool:
        """检查股票是否在冷却期内"""
        if stock_code not in self.cooldown_tracker:
            return False
        last_alert_time = self.cooldown_tracker[stock_code]
        elapsed = (datetime.now() - last_alert_time).total_seconds()
        return elapsed < self.cooldown_seconds

    def _update_cooldown(self, stock_code: str):
        """更新冷却时间"""
        self.cooldown_tracker[stock_code] = datetime.now()
        self.logger.debug(f"股票 {stock_code} 进入冷却期 ({self.cooldown_seconds}秒)")

    def _cleanup_expired_cooldowns(self):
        """清理过期的冷却记录"""
        now = datetime.now()
        expired = [
            code for code, last_time in self.cooldown_tracker.items()
            if (now - last_time).total_seconds() >= self.cooldown_seconds
        ]
        for code in expired:
            del self.cooldown_tracker[code]

        if len(self.cooldown_tracker) > 10000:
            sorted_codes = sorted(self.cooldown_tracker.items(), key=lambda x: x[1])
            for code, _ in sorted_codes[:len(self.cooldown_tracker) - 5000]:
                del self.cooldown_tracker[code]

    async def process_market_data(self, market_data: Dict[str, MarketSnapshot]) -> List[StrategySignal]:
        """处理市场数据"""
        alerts = []

        now = datetime.now()
        current_time = now.time()
        open_ignore_end = datetime.strptime("09:33:00", "%H:%M:%S").time()

        if self.open_ignore_start is None and current_time >= datetime.strptime("09:30:00", "%H:%M:%S").time() and current_time < open_ignore_end:
            self.open_ignore_start = now
            self.logger.info(f"进入开盘忽略期（9:30-9:33），将忽略{self.open_ignore_seconds}秒")

        if self.open_ignore_start is not None:
            elapsed = (now - self.open_ignore_start).total_seconds()
            if elapsed < self.open_ignore_seconds:
                return alerts
            else:
                self.logger.info("开盘忽略期结束，恢复正常预警")
                self.open_ignore_start = None

        today_date = now.date()
        current_minute = now.replace(second=0, microsecond=0)

        for code, snapshot in market_data.items():
            if self._is_in_cooldown(code):
                continue

            if snapshot.timestamp:
                data_time = snapshot.timestamp
                if isinstance(data_time, datetime):
                    data_datetime = data_time
                elif isinstance(data_time, (int, float)):
                    data_datetime = datetime.fromtimestamp(data_time)
                else:
                    data_datetime = None

                if data_datetime is None:
                    self.logger.warning(f"股票 {code} 数据时间解析失败，跳过")
                    continue

                if data_datetime.date() != today_date:
                    self.logger.debug(f"股票 {code} 数据不是今日 ({data_datetime.date()} vs {today_date})，跳过")
                    continue

                data_minute = data_datetime.replace(second=0, microsecond=0)
                time_diff = (current_minute - data_minute).total_seconds()
                if time_diff > 60:
                    self.logger.debug(f"股票 {code} 数据超过1分钟 ({int(time_diff)}秒)，跳过")
                    continue

            if snapshot.amount >= self.big_order_amount_threshold:
                alert = self._create_big_order_alert(snapshot)
                alerts.append(alert)
                self._update_cooldown(code)

                if self.notification_service:
                    await self.notification_service.send_notification(alert)

        return alerts

    async def start_cleanup_loop(self):
        """启动定时冷却清理循环"""
        while True:
            await asyncio.sleep(60)
            self._cleanup_expired_cooldowns()
    
    def _create_big_order_alert(self, snapshot: MarketSnapshot) -> StrategySignal:
        """创建大单预警"""
        self.alerts_generated += 1
        self.last_alert_time = datetime.now()

        direction = snapshot.direction if snapshot.direction else Direction.BUY
        alert_type = AlertType.BIG_ORDER_BUY if direction == Direction.BUY else AlertType.BIG_ORDER_SELL
        signal_type = "BUY" if direction == Direction.BUY else "SELL"

        return StrategySignal(
            stock_code=snapshot.code,
            stock_name=snapshot.name,
            signal_type=signal_type,
            alert_type=alert_type,
            direction=direction,
            price=snapshot.price,
            volume=snapshot.volume,
            amount=snapshot.amount,
            trigger_time=datetime.now(),
            status="active"
        )
    
    async def start(self):
        """启动引擎"""
        self.logger.info("预警引擎启动")
        asyncio.create_task(self.start_cleanup_loop())
    
    async def stop(self):
        """停止引擎"""
        self.logger.info("预警引擎停止")
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return {
            "status": "healthy",
            "thresholds": {
                "big_order_amount": self.big_order_amount_threshold,
                "big_order_volume": self.big_order_volume_threshold
            },
            "alerts_generated": self.alerts_generated,
            "last_alert_time": self.last_alert_time.isoformat() if self.last_alert_time else None
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "strategies_active": 1,  # 大单检测策略
            "alerts_generated": self.alerts_generated,
            "last_alert_time": self.last_alert_time
        }


# ==================== 主系统 ====================
class DDYJSystem:
    """大单预警系统"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        
        # 配置日志
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # 系统组件
        self.data_source = None
        self.alert_engine = None
        self.notification_service = None
        self.data_filter = DataFilter()
        self.block_name_mapper = BlockNameMapper()
        self.block_monitor = BlockMonitor()
        self.data_calculator = DataCalculator()
        self.config_hot_reload = ConfigHotReload("config/system_config.json")
        self.config_hot_reload.register_callback(self._on_config_reload)
        
        # 系统状态
        self.running = False
        self.start_time = None
        self.shutdown_requested = False
        self._main_loop = None
        
        # 订阅配置 - 使用 set 提高查找效率
        self.subscribe_stocks = set(self.config.get("subscribe_stocks", []))
        self.monitored_blocks = set(self.config.get("monitored_blocks", []))
        
        # 统计信息
        self.stats = {
            "start_time": None,
            "uptime_seconds": 0,
            "data_received": 0,
            "data_processed": 0,
            "alerts_generated": 0,
            "notifications_sent": 0,
            "errors": 0,
            "last_data_time": None,
            "memory_usage_mb": 0,
            "avg_process_latency_ms": 0,
            "avg_alert_latency_ms": 0
        }
        self._latency_records = []
        self._alert_latency_records = []
        
        # 信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("大单预警系统初始化完成")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "subscribe_stocks": [],
            "monitored_blocks": ["GN880609", "GN880958"],
            "big_order_threshold_amount": 5000000,
            "big_order_threshold_volume": 10000,
            "enable_tdx_notification": True,
            "enable_feishu_notification": True,
            "log_level": "INFO",
            "log_file": "ddyj_system.log",
            "enable_monitoring": True,
            "metrics_interval": 60,
            "health_check_interval": 30
        }
    
    def _setup_logging(self):
        """配置日志"""
        log_level = getattr(logging, self.config.get("log_level", "INFO").upper(), logging.INFO)
        
        # 创建日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(log_level)
        
        # 文件处理器
        file_handler = logging.handlers.RotatingFileHandler(
            self.config.get("log_file", "ddyj_system.log"),
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(log_level)
        
        # 配置根日志
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理"""
        self.logger.info(f"收到信号 {signum}，正在关闭系统...")
        self.shutdown_requested = True

    def _on_config_reload(self, new_config: Dict[str, Any]):
        """配置热加载回调"""
        self.logger.info("检测到配置变更，开始热加载...")

        if "subscribe_stocks" in new_config:
            self.subscribe_stocks = set(new_config["subscribe_stocks"])
            self.logger.info(f"订阅股票已更新: {len(self.subscribe_stocks)} 只")

        if "big_order_threshold_amount" in new_config and self.alert_engine:
            self.alert_engine.set_thresholds(
                big_order_amount=new_config.get("big_order_threshold_amount"),
                big_order_volume=new_config.get("big_order_threshold_volume", 10000)
            )
            self.logger.info("预警阈值已更新")

        block_file = "config/monitored_blocks.txt"
        if os.path.exists(block_file):
            current_mtime = os.path.getmtime(block_file)
            if not hasattr(self, '_last_block_file_mtime') or current_mtime > self._last_block_file_mtime:
                self._last_block_file_mtime = current_mtime
                self.subscribe_stocks.clear()
                self._update_monitored_stocks_from_blocks()
                self.logger.info("板块配置已热加载")

    def _update_monitored_stocks_from_blocks(self):
        """根据配置的板块文件更新监控股票"""
        block_file = "data/ddyj_config.txt"
        try:
            if not os.path.exists(block_file):
                self.logger.warning(f"板块配置文件不存在: {block_file}")
                return

            self.block_name_mapper.set_stock_blocks(self.data_source.stock_blocks)

            with open(block_file, 'r', encoding='utf-8') as f:
                for line in f:
                    expr = line.strip()
                    if not expr or expr.startswith('#'):
                        continue

                    stocks = self.block_name_mapper.resolve_block_expression(expr)
                    if stocks:
                        self.logger.info(f"板块 '{expr}' 解析出 {len(stocks)} 只股票")
                        self.subscribe_stocks.update(stocks)
                    else:
                        self.logger.warning(f"板块 '{expr}' 解析结果为空")

        except Exception as e:
            self.logger.error(f"读取板块配置失败: {e}")
    
    async def initialize(self) -> bool:
        """初始化系统组件"""
        self.logger.info("开始初始化系统组件...")

        try:
            # 0. 初始化ConsumerAPI共享内存连接（只读共享内存，不读JSON）
            self.logger.info("初始化ConsumerAPI共享内存...")
            try:
                init_consumer_only("tdx_l2_shared_mem")
            except Exception as e:
                self.logger.error(f"共享内存连接失败: {e}")
                self.logger.error("L2监控必须使用共享内存，请确保服务器端已启动")
                return False

            # 1. 创建ConsumerAPI数据源
            self.logger.info("连接ConsumerAPI数据源（共享内存）...")
            self.data_source = ConsumerDataSource()

            if not self.data_source.connect():
                self.logger.error("连接共享内存失败")
                return False

            # 2. 创建通知服务
            self.logger.info("创建通知服务...")
            from tdx_unified_server_with_consumer import get_consumer_api
            api = get_consumer_api()
            self.notification_service = NotificationService(api.block_loader if api else None)

            # 配置通知服务
            if self.config.get("enable_tdx_notification", True):
                self.notification_service.tdx_enabled = True
                self.logger.info("  通达信通知: 启用")

            if self.config.get("enable_feishu_notification", True):
                self.notification_service.feishu_enabled = True
                self.logger.info("  飞书通知: 启用")

            # 3. 创建预警引擎
            self.logger.info("创建预警引擎...")
            self.alert_engine = AlertEngine()

            # 配置预警引擎阈值
            self.alert_engine.set_thresholds(
                big_order_amount=self.config.get("big_order_threshold_amount", 5000000),
                big_order_volume=self.config.get("big_order_threshold_volume", 10000)
            )

            # 连接通知服务
            self.alert_engine.connect_notification_service(self.notification_service)
            self.logger.info("  预警引擎已连接通知服务")

            # 4. 加载板块名称映射
            self.logger.info("加载板块名称映射...")
            self.block_name_mapper.set_api_provider(self.data_source.get_block_stocks)
            self.block_name_mapper.load()

            # 5. 根据板块表达式更新监控股票
            self.logger.info("解析板块表达式...")
            self._update_monitored_stocks_from_blocks()

            # 6. 设置订阅股票列表到数据源
            self.logger.info("设置订阅股票列表...")
            self.data_source.set_subscribe_stocks(self.subscribe_stocks)

            # 7. 注册数据回调
            self.logger.info("注册数据回调...")
            self.data_source.register_callback("stock_realtime", self._handle_stock_data)

            self.logger.info(f"[OK] 系统初始化完成，监控股票: {len(self.subscribe_stocks)} 只")
            return True
            
        except Exception as e:
            self.logger.error(f"系统初始化失败: {e}")
            await self.shutdown()
            return False
    
    def _handle_stock_data(self, data_packet: Dict[str, Any]):
        """处理股票数据"""
        try:
            data = data_packet.get("data", {})
            stock_code = data.get("code", "")

            if not self.data_filter.filter_market_data(data):
                return

            blocks = data.get("blocks", [])
            if blocks:
                self.data_source.stock_blocks[stock_code] = blocks

            if stock_code not in self.subscribe_stocks:
                return

            self.stats["data_received"] += 1
            self.stats["last_data_time"] = datetime.now()

            direction = None
            if "direction" in data:
                try:
                    direction = Direction(data.get("direction"))
                except (ValueError, TypeError):
                    direction = Direction.BUY

            price_val = data.get("price")
            volume_val = data.get("volume")
            amount_val = data.get("amount")
            open_val = data.get("open", price_val)
            high_val = data.get("high", price_val)
            low_val = data.get("low", price_val)
            pre_close_val = data.get("pre_close", price_val)

            processed_data = {
                "code": stock_code,
                "name": data.get("name", ""),
                "price": float(price_val) if price_val is not None else 0.0,
                "volume": int(volume_val) if volume_val is not None else 0,
                "amount": float(amount_val) if amount_val is not None else 0.0,
                "time": data.get("time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                "open": float(open_val) if open_val is not None else 0.0,
                "high": float(high_val) if high_val is not None else 0.0,
                "low": float(low_val) if low_val is not None else 0.0,
                "pre_close": float(pre_close_val) if pre_close_val is not None else 0.0,
                "direction": direction,
                "blocks": blocks
            }

            self.logger.debug(f"处理股票数据: {stock_code} - 价格: {processed_data['price']}")

            if self.alert_engine and self._main_loop:
                try:
                    data_copy = processed_data.copy()
                    self._main_loop.call_soon_threadsafe(
                        lambda pd=data_copy: self._main_loop.create_task(self._send_to_alert_engine(pd))
                    )
                except Exception:
                    pass

            self.stats["data_processed"] += 1

        except Exception as e:
            import traceback
            self.logger.error(f"处理股票数据失败: {e}")
            self.logger.error(f"  股票代码: {stock_code if 'stock_code' in dir() else 'unknown'}")
            self.logger.error(f"  数据: {data if 'data' in dir() else 'unknown'}")
            self.logger.error(f"  traceback: {traceback.format_exc()}")
            self.stats["errors"] += 1
    
    async def _send_to_alert_engine(self, data: Dict[str, Any]):
        """发送数据到预警引擎"""
        start_time = time.time()
        try:
            if self.alert_engine:
                direction_val = data.get('direction')
                if direction_val is None:
                    direction_val = Direction.BUY

                data_type = data.get('type', '')
                if data_type == 'tick_delta':
                    amount_delta = data.get('amount_delta', 0)
                    snapshot = MarketSnapshot(
                        code=data.get('code', ''),
                        name=data.get('name', ''),
                        price=data.get('price') or 0.0,
                        volume=data.get('volume_delta') or 0,
                        amount=amount_delta,
                        open=data.get('price') or 0.0,
                        high=data.get('price') or 0.0,
                        low=data.get('price') or 0.0,
                        pre_close=data.get('price') or 0.0,
                        timestamp=datetime.now(),
                        direction=direction_val
                    )
                else:
                    snapshot = MarketSnapshot(
                        code=data.get('code', ''),
                        name=data.get('name', ''),
                        price=data.get('price') or 0.0,
                        volume=data.get('volume') or 0,
                        amount=data.get('amount') or 0.0,
                        open=data.get('open') or data.get('price') or 0.0,
                        high=data.get('high') or data.get('price') or 0.0,
                        low=data.get('low') or data.get('price') or 0.0,
                        pre_close=data.get('pre_close') or data.get('price') or 0.0,
                        timestamp=datetime.now(),
                        direction=direction_val
                    )

                market_data = {data['code']: snapshot}

                alert_start = time.time()
                alert_results = await self.alert_engine.process_market_data(market_data)
                alert_latency = (time.time() - alert_start) * 1000

                self._alert_latency_records.append(alert_latency)
                if len(self._alert_latency_records) > 100:
                    self._alert_latency_records = self._alert_latency_records[-100:]

                if alert_results and len(alert_results) > 0:
                    current_alerts = self.stats["alerts_generated"] + len(alert_results)
                    self.stats["alerts_generated"] = current_alerts
                    self.logger.info(f"生成预警 #{current_alerts}: {data['code']} - {len(alert_results)}个预警")

                self.logger.debug(f"数据已发送到预警引擎: {data['code']}")
        except Exception as e:
            self.logger.error(f"发送数据到预警引擎失败: {e}")
            self.stats["errors"] += 1
        finally:
            latency = (time.time() - start_time) * 1000
            self._latency_records.append(latency)
            if len(self._latency_records) > 100:
                self._latency_records = self._latency_records[-100:]
    
    async def start(self) -> bool:
        """启动系统"""
        if self.running:
            self.logger.warning("系统已经在运行中")
            return False
        
        self.logger.info("启动大单预警系统...")
        self.start_time = datetime.now()
        self.stats["start_time"] = self.start_time
        self.running = True
        self._main_loop = asyncio.get_running_loop()
        
        try:
            # 1. 启动数据源读取循环
            self.logger.info("启动数据源读取循环...")
            self.data_source.start_reading_loop(interval=0.1)

            # 2. 启动预警引擎
            self.logger.info("启动预警引擎...")
            await self.alert_engine.start()

            # 3. 启动通知服务
            self.logger.info("启动通知服务...")
            await self.notification_service.start()

            self.logger.info("[OK] 大单预警系统已启动")
            self.logger.info(f"订阅股票数量: {len(self.subscribe_stocks)}")
            self.logger.info(f"监控板块数量: {len(self.monitored_blocks)}")
            self.logger.info(f"大单阈值: {self.alert_engine.big_order_amount_threshold:,}元")
            
            # 4. 启动监控循环（如果启用）
            if self.config.get("enable_monitoring", True):
                asyncio.create_task(self._monitoring_loop())
            
            # 5. 启动健康检查循环（如果启用）
            if self.config.get("health_check_interval", 0) > 0:
                asyncio.create_task(self._health_check_loop())
            
            return True
            
        except Exception as e:
            self.logger.error(f"系统启动失败: {e}")
            await self.shutdown()
            return False
    
    async def _monitoring_loop(self):
        """监控循环"""
        self.logger.info("启动监控循环...")
        
        interval = self.config.get("metrics_interval", 60)
        
        while self.running and not self.shutdown_requested:
            try:
                await asyncio.sleep(interval)
                
                # 更新运行时间
                if self.start_time:
                    self.stats["uptime_seconds"] = (datetime.now() - self.start_time).total_seconds()
                
                # 打印监控信息
                uptime_str = self._format_uptime(self.stats["uptime_seconds"])
                
                self.logger.info(f"系统监控 - 运行时间: {uptime_str}, "
                               f"接收数据: {self.stats['data_received']}, "
                               f"处理数据: {self.stats['data_processed']}, "
                               f"生成预警: {self.stats['alerts_generated']}, "
                               f"发送通知: {self.stats['notifications_sent']}, "
                               f"延迟: {self.stats['avg_process_latency_ms']:.1f}ms")

                if self._latency_records:
                    self.stats['avg_process_latency_ms'] = sum(self._latency_records) / len(self._latency_records)
                if self._alert_latency_records:
                    self.stats['avg_alert_latency_ms'] = sum(self._alert_latency_records) / len(self._alert_latency_records)

                try:
                    import psutil
                    process = psutil.Process()
                    memory_info = process.memory_info()
                    self.stats['memory_usage_mb'] = memory_info.rss / 1024 / 1024
                    self.logger.info(f"内存占用: {self.stats['memory_usage_mb']:.1f}MB")
                except ImportError:
                    pass
                
                # 检查最后数据时间
                last_data = self.stats.get("last_data_time")
                if last_data:
                    data_age = (datetime.now() - last_data).total_seconds()
                    if data_age > 60:
                        self.logger.warning(f"最后数据接收于 {data_age:.1f} 秒前")

                # 检查配置热加载
                self.config_hot_reload.check_reload()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"监控循环错误: {e}")
                await asyncio.sleep(5)
    
    async def _health_check_loop(self):
        """健康检查循环"""
        self.logger.info("启动健康检查循环...")
        
        interval = self.config.get("health_check_interval", 30)
        
        while self.running and not self.shutdown_requested:
            try:
                await asyncio.sleep(interval)
                
                # 执行健康检查
                health = await self.health_check()
                
                if health["status"] != "healthy":
                    self.logger.warning(f"系统健康状态: {health['status']}")
                    self.logger.warning(f"健康检查详情: {json.dumps(health, ensure_ascii=False, indent=2)}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"健康检查循环错误: {e}")
                await asyncio.sleep(5)
    
    def _format_uptime(self, seconds: float) -> str:
        """格式化运行时间"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds_int = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{seconds_int:02d}"
    
    async def run(self) -> bool:
        """运行系统"""
        # 初始化
        if not await self.initialize():
            return False
        
        # 启动
        if not await self.start():
            return False
        
        # 主循环
        try:
            self.logger.info("系统进入主运行循环...")
            
            while self.running and not self.shutdown_requested:
                await asyncio.sleep(1)
                
                # 更新通知统计
                if self.notification_service:
                    notify_stats = self.notification_service.get_stats()
                    self.stats["notifications_sent"] = notify_stats.get("notifications_sent", 0)
            
        except KeyboardInterrupt:
            self.logger.info("收到键盘中断信号")
        except Exception as e:
            self.logger.error(f"系统运行错误: {e}")
        finally:
            await self.shutdown()
        
        return True
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health = {
            "status": "unknown",
            "timestamp": datetime.now().isoformat(),
            "components": {},
            "system": {
                "running": self.running,
                "uptime_seconds": self.stats["uptime_seconds"],
                "shutdown_requested": self.shutdown_requested
            }
        }
        
        try:
            # 检查数据源
            if self.data_source:
                client_stats = self.data_source.get_stats()
                client_healthy = client_stats.get("connected", False)
                health["components"]["data_source"] = {
                    "status": "healthy" if client_healthy else "unhealthy",
                    "connected": client_healthy,
                    "stats": client_stats
                }
            else:
                health["components"]["shared_memory_client"] = {"status": "not_initialized"}
            
            # 检查预警引擎
            if self.alert_engine:
                alert_health = self.alert_engine.health_check()
                health["components"]["alert_engine"] = alert_health
            else:
                health["components"]["alert_engine"] = {"status": "not_initialized"}
            
            # 检查通知服务
            if self.notification_service:
                notify_health = self.notification_service.health_check()
                health["components"]["notification_service"] = notify_health
            else:
                health["components"]["notification_service"] = {"status": "not_initialized"}
            
            # 确定总体状态
            all_healthy = True
            for component, status in health["components"].items():
                if isinstance(status, dict) and status.get("status") not in ["healthy", "running"]:
                    all_healthy = False
                    break
            
            health["status"] = "healthy" if all_healthy and self.running else "unhealthy"
            
        except Exception as e:
            health["status"] = "error"
            health["error"] = str(e)
        
        return health
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self.stats.copy()
        
        # 格式化运行时间
        if stats["uptime_seconds"]:
            stats["uptime_formatted"] = self._format_uptime(stats["uptime_seconds"])
        else:
            stats["uptime_formatted"] = "00:00:00"
        
        # 添加组件统计
        if self.data_source:
            mem_stats = self.data_source.get_stats()
            stats["data_source"] = {
                "connected": mem_stats.get("connected", False),
                "stocks_tracked": mem_stats.get("stocks_tracked", 0)
            }
        
        if self.alert_engine:
            alert_stats = self.alert_engine.get_stats()
            stats["alert_engine"] = {
                "strategies_active": alert_stats.get("strategies_active", 0),
                "alerts_generated": alert_stats.get("alerts_generated", 0),
                "last_alert_time": alert_stats.get("last_alert_time")
            }
        
        if self.notification_service:
            notify_stats = self.notification_service.get_stats()
            stats["notification_service"] = {
                "tdx_enabled": notify_stats.get("tdx_enabled", False),
                "feishu_enabled": notify_stats.get("feishu_enabled", False),
                "notifications_sent": notify_stats.get("notifications_sent", 0)
            }
        
        return stats
    
    async def shutdown(self):
        """关闭系统"""
        if not self.running:
            return
        
        self.logger.info("正在关闭系统...")
        self.running = False
        self.shutdown_requested = True
        
        try:
            # 停止数据源
            if self.data_source:
                self.logger.info("停止数据源...")
                self.data_source.disconnect()

            # 停止预警引擎
            if self.alert_engine:
                self.logger.info("停止预警引擎...")
                await self.alert_engine.stop()

            # 停止通知服务
            if self.notification_service:
                self.logger.info("停止通知服务...")
                await self.notification_service.stop()
            
            # 计算总运行时间
            if self.start_time:
                total_time = datetime.now() - self.start_time
                self.logger.info(f"系统总运行时间: {total_time}")
            
            # 打印最终统计
            stats = self.get_stats()
            self.logger.info(f"最终统计:")
            self.logger.info(f"  运行时间: {stats['uptime_formatted']}")
            self.logger.info(f"  接收数据: {stats['data_received']}")
            self.logger.info(f"  处理数据: {stats['data_processed']}")
            self.logger.info(f"  生成预警: {stats['alerts_generated']}")
            self.logger.info(f"  发送通知: {stats['notifications_sent']}")
            self.logger.info(f"  错误次数: {stats['errors']}")
            
            self.logger.info("[OK] 系统已安全关闭")
            
        except Exception as e:
            self.logger.error(f"关闭系统时出错: {e}")
        finally:
            # 确保进程退出
            sys.exit(0)


# ==================== 主函数 ====================
async def main():
    """主函数"""
    print("=" * 60)
    print("大单预警系统")
    print("单一文件完整实现")
    print("基于L1-End内存共享进程内调用方案")
    print("=" * 60)
    
    # 创建系统
    system = DDYJSystem()
    
    # 运行系统
    try:
        success = await system.run()
        if not success:
            logging.error("系统运行失败")
            sys.exit(1)
    except Exception as e:
        import traceback
        logging.error(f"系统运行失败: {e}")
        logging.error(f"详细错误: {traceback.format_exc()}")
        await system.shutdown()
        sys.exit(1)


async def test_feishu_notification():
    """测试飞书通知功能"""
    print("[TEST] 测试飞书通知功能...")

    notifier = FeishuNotifier()

    test_signal = StrategySignal(
        stock_code="000001",
        stock_name="平安银行",
        signal_type="BUY",
        alert_type=AlertType.BIG_ORDER_BUY,
        direction=Direction.BUY,
        price=15.80,
        volume=1000000,
        amount=15800000,
        trigger_time=datetime.now()
    )
    
    print(f"[SEND] 发送测试信号: {test_signal.stock_name} ({test_signal.stock_code})")
    print(f"       价格: {test_signal.price:.2f}元")
    print(f"       金额: {abs(test_signal.amount)/10000:.0f}万元")
    
    # 发送通知
    success = await notifier.send_alert(test_signal)
    
    if success:
        print("[SUCCESS] 飞书通知测试成功！请检查飞书群是否收到消息。")
    else:
        print("[ERROR] 飞书通知测试失败。")
    
    # 关闭HTTP客户端
    await notifier.close()
    
    return success


if __name__ == "__main__":
    # 设置事件循环策略（Windows需要）
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == "--test-feishu":
        # 运行飞书测试
        asyncio.run(test_feishu_notification())
    else:
        # 运行主函数
        asyncio.run(main())