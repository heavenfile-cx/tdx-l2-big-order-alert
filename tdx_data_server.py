#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通达信数据服务器 - 基于连接池的稳定版本

核心特性：
1. 连接池管理：控制TQ连接数量，避免崩溃
2. 分批拉取：串行分批获取快照，避免并发问题
3. 成交量检测：监控成交量变化，触发逐笔拉取
4. 大单预警：检测大单并写入共享内存
"""

import os
import sys
import json
import time
import signal
import logging
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime, time as dt_time
from multiprocessing import Manager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("tdx_data_server.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TDXDataServer")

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

from tq_connection_pool import TQConnectionPool
from shared_storage import AlertSignal, SnapshotData, SharedStorage, get_shared_storage
from tdx_data_helper import TDXDataHelper

DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
TDX_DIR = r"D:\new_tdx64\T0002"
CONFIG_FILE = os.path.join(DATA_DIR, "ddyj_monitor.json")
CONFIG_TXT = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"

TRADING_START = dt_time(9, 15)
TRADING_END = dt_time(15, 5)


def is_trading_time() -> bool:
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    current_time = now.time()
    return TRADING_START <= current_time <= TRADING_END


class TDXDataServer:
    def __init__(self, max_connections: int = 3):
        self.conn_pool = TQConnectionPool(max_size=max_connections)
        self.data_helper = TDXDataHelper()
        
        self.shared_storage = get_shared_storage()
        
        self.all_stocks: List[str] = []
        self.monitored_stocks: List[str] = []
        self.batch_size = 50
        self.current_batch_idx = 0
        
        self.snapshot_cache: Dict[str, Dict] = {}
        self.last_volumes: Dict[str, int] = {}
        
        self.buy_amount = 5000000
        self.buy_volume = 10000
        self.sell_amount = 5000000
        self.sell_volume = 10000
        
        self.running = False
        self.stop_event = threading.Event()
        self.poll_interval = 0.1
        
        self.stats = {
            "start_time": time.time(),
            "total_snapshots": 0,
            "total_ticks": 0,
            "total_alerts": 0,
        }
        
        logger.info(f"TDXDataServer 初始化完成, 连接池大小: {max_connections}")

    def load_config(self) -> None:
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.buy_amount = config.get("buy_threshold", {}).get("amount", 5000000)
                    self.buy_volume = config.get("buy_threshold", {}).get("volume", 10000)
                    self.sell_amount = config.get("sell_threshold", {}).get("amount", 5000000)
                    self.sell_volume = config.get("sell_threshold", {}).get("volume", 10000)
                    logger.info(f"配置加载: buy>={self.buy_amount}, sell>={self.sell_amount}")
            
            if os.path.exists(CONFIG_TXT):
                with open(CONFIG_TXT, 'r', encoding='utf-8-sig', errors='ignore') as f:
                    lines = [line.strip() for line in f.readlines()]
                
                sectors = []
                for line in lines:
                    if not line or line.startswith('#'):
                        continue
                    if line in ['策略自选', '持仓', '持有']:
                        continue
                    sectors.append(line)
                
                all_stocks = set()
                
                if '策略自选' in lines or '策略自选' in ''.join(lines):
                    zxg_stocks = self._get_tdx_stocks()
                    all_stocks.update(zxg_stocks)
                    logger.info(f"从自选股添加 {len(zxg_stocks)} 只股票")
                
                if '持仓' in lines or '持有' in lines:
                    cc_stocks = self._get_tdx_stocks()
                    all_stocks.update(cc_stocks)
                    logger.info(f"从持仓添加 {len(cc_stocks)} 只股票")
                
                for sector in sectors:
                    sector_stocks = self._get_sector_stocks(sector)
                    all_stocks.update(sector_stocks)
                
                self.monitored_stocks = [s for s in all_stocks if self._is_valid_stock(s)]
                logger.info(f"监控股票池: {len(self.monitored_stocks)} 只")
            
            if not self.monitored_stocks:
                self.monitored_stocks = self._get_tdx_stocks()
                self.monitored_stocks = [s for s in self.monitored_stocks if self._is_valid_stock(s)]
                logger.info(f"使用默认股票池: {len(self.monitored_stocks)} 只")
                
        except Exception as e:
            logger.error(f"配置加载失败: {e}")
            self.monitored_stocks = ["000001.SZ"]

    def _is_valid_stock(self, code: str) -> bool:
        if code.startswith('74#'):
            return False
        if len(code) >= 3 and code[:3] in ['160', '161', '162', '163', '164', '165', '166', '167', '168', '150']:
            return False
        if len(code) >= 3 and code[:3] == '030':
            return False
        return True

    def _get_tdx_stocks(self) -> List[str]:
        stocks = []
        zxg_file = os.path.join(TDX_DIR, "blocknew", "ZXG.blk")
        if os.path.exists(zxg_file):
            try:
                with open(zxg_file, 'r', encoding='gbk', errors='ignore') as f:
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
                        if market_code == '1':
                            market = "SH"
                        else:
                            market = "SZ"
                    else:
                        stock_code = code[:6]
                        market = "SH" if stock_code.startswith("6") else "SZ"
                    full_code = f"{stock_code}.{market}"
                    if full_code not in stocks:
                        stocks.append(full_code)
                        
            except Exception as e:
                logger.error(f"读取自选股失败: {e}")
        return stocks

    def _get_sector_stocks(self, sector_expr: str) -> List[str]:
        stocks = []
        file_stocks = self._get_block_stocks_from_file(sector_expr)
        if file_stocks:
            logger.info(f"板块 [{sector_expr}]: {len(file_stocks)} 只 (从文件)")
            return file_stocks
        
        conn = self.conn_pool.get_connection()
        if not conn:
            return stocks
        
        try:
            if 'and' in sector_expr.lower():
                parts = [p.strip() for p in sector_expr.split('and')]
                set_result = None
                for part in parts:
                    part_stocks = set(self._get_block_stocks_from_file(part))
                    if not part_stocks and hasattr(conn, 'get_stock_list_in_sector'):
                        part_stocks = set(conn.get_stock_list_in_sector(part, block_type=11) or [])
                    if not part_stocks and hasattr(conn, 'get_stock_list_in_sector'):
                        part_stocks = set(conn.get_stock_list_in_sector(part, block_type=12) or [])
                    if set_result is None:
                        set_result = part_stocks
                    else:
                        set_result &= part_stocks
                stocks = list(set_result) if set_result else []
            else:
                stocks = self._get_block_stocks_from_file(sector_expr)
                if not stocks and hasattr(conn, 'get_stock_list_in_sector'):
                    stocks = conn.get_stock_list_in_sector(sector_expr, block_type=11) or []
                if not stocks and hasattr(conn, 'get_stock_list_in_sector'):
                    stocks = conn.get_stock_list_in_sector(sector_expr, block_type=12) or []
        finally:
            self.conn_pool.release_connection(conn)
        
        logger.info(f"板块 [{sector_expr}]: {len(stocks)} 只")
        return stocks

    def _get_block_stocks_from_file(self, block_name: str) -> List[str]:
        stocks = []
        block_dir = os.path.join(TDX_DIR, "blocknew")
        if not os.path.exists(block_dir):
            return stocks
        
        blk_path = os.path.join(block_dir, f"{block_name}.blk")
        if not os.path.exists(blk_path):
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
                code = code.strip()
                if len(code) == 7:
                    market_code = code[0]
                    stock_code = code[1:7]
                    if market_code == '1':
                        market = "SH"
                    else:
                        market = "SZ"
                else:
                    stock_code = code[:6]
                    market = "SH" if stock_code.startswith("6") else "SZ"
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)
                    
        except Exception as e:
            logger.error(f"读取板块文件失败 {block_name}: {e}")
        
        return stocks

    def _load_and_save_blocks(self) -> None:
        blocks_data = {}
        block_dir = os.path.join(TDX_DIR, "blocknew")
        
        logger.info(f"正在加载板块数据: {block_dir}")
        
        if os.path.exists(block_dir):
            for filename in os.listdir(block_dir):
                if filename.endswith('.blk'):
                    block_name = filename[:-4]
                    stocks = self._get_block_stocks_from_file(block_name)
                    if stocks:
                        blocks_data[block_name] = stocks
                        logger.debug(f"板块 [{block_name}]: {len(stocks)} 只")
        else:
            logger.warning(f"板块目录不存在: {block_dir}")
        
        zxg_stocks = self._get_tdx_stocks()
        if zxg_stocks:
            blocks_data["策略自选"] = zxg_stocks
        
        if blocks_data:
            self.shared_storage.update_blocks(blocks_data)
            logger.info(f"板块数据已保存: {len(blocks_data)} 个板块")
        else:
            logger.warning("没有加载到任何板块数据")

    def fetch_snapshot_batch(self) -> None:
        if not self.monitored_stocks:
            return
        
        conn = self.conn_pool.get_connection()
        if not conn:
            logger.warning("获取连接失败，跳过本批次")
            return
        
        try:
            start = self.current_batch_idx
            end = min(start + self.batch_size, len(self.monitored_stocks))
            batch_codes = self.monitored_stocks[start:end]
            
            for code in batch_codes:
                try:
                    snapshot = self._fetch_single_snapshot(conn, code)
                    if snapshot:
                        self._process_snapshot(conn, code, snapshot)
                except Exception as e:
                    logger.debug(f"处理 {code} 失败: {e}")
                    
        finally:
            self.conn_pool.release_connection(conn)
        
        self.current_batch_idx = end if end < len(self.monitored_stocks) else 0
        self.stats["total_snapshots"] += len(batch_codes)

    def _fetch_single_snapshot(self, conn, code: str) -> Optional[Dict]:
        try:
            if hasattr(conn, 'get_market_snapshot'):
                snapshot = conn.get_market_snapshot(code)
                if snapshot:
                    return dict(snapshot) if not isinstance(snapshot, dict) else snapshot
            return None
        except Exception as e:
            logger.debug(f"获取快照失败 {code}: {e}")
            return None

    def _process_snapshot(self, conn, code: str, snapshot: Dict) -> None:
        price = snapshot.get("now", 0) or snapshot.get("last_price", 0)
        current_vol = snapshot.get("vol", 0) or snapshot.get("volume", 0)
        
        if not price or not current_vol:
            return
        
        self.snapshot_cache[code] = snapshot
        
        snapshot_data = SnapshotData(
            code=code,
            name=snapshot.get("stock_name", snapshot.get("name", "")),
            last_price=float(price),
            open=float(snapshot.get("open", 0)),
            high=float(snapshot.get("high", 0)),
            low=float(snapshot.get("low", 0)),
            volume=int(current_vol),
            amount=float(snapshot.get("amount", 0)),
            bid_price1=float(snapshot.get("bid_price1", 0)),
            bid_volume1=int(snapshot.get("bid_volume1", 0)),
            ask_price1=float(snapshot.get("ask_price1", 0)),
            ask_volume1=int(snapshot.get("ask_volume1", 0)),
            timestamp=time.time(),
            up_limit=float(snapshot.get("up_limit", 0)),
            down_limit=float(snapshot.get("down_limit", 0)),
        )
        self.shared_storage.update_snapshot(code, snapshot_data)
        
        if code in self.last_volumes and current_vol > self.last_volumes[code]:
            self._check_and_fetch_ticks(conn, code, snapshot)
        
        self.last_volumes[code] = current_vol

    def _check_and_fetch_ticks(self, conn, code: str, snapshot: Dict) -> None:
        try:
            is_valid, msg = self.data_helper.is_valid_stock(snapshot)
            if not is_valid:
                return
            
            is_valid, msg = self.data_helper.validate_price(snapshot, code)
            if not is_valid:
                logger.debug(f"价格校验失败 {code}: {msg}")
                return
            
            ticks = self._get_active_ticks(conn, code, snapshot)
            
            for tick_data in ticks:
                tick = tick_data.get("tick", {})
                direction = tick.get("direction", 0)
                
                if direction == 0:
                    continue
                
                price = tick.get("price", 0)
                volume = tick.get("volume", 0)
                amount = tick.get("turnover", 0)
                
                alert_type = None
                if direction == 1 and amount >= self.buy_amount:
                    alert_type = "BIG BUY"
                elif direction == 2 and amount >= self.sell_amount:
                    alert_type = "BIG SELL"
                
                if alert_type:
                    self._create_and_send_alert(code, alert_type, tick, snapshot)
                    
            self.stats["total_ticks"] += len(ticks)
            
        except Exception as e:
            logger.debug(f"逐笔处理失败 {code}: {e}")

    def _get_active_ticks(self, conn, code: str, snapshot: Dict) -> List[Dict]:
        try:
            if not hasattr(conn, 'get_history_ticks'):
                return []
            
            ticks = conn.get_history_ticks(code, count=10)
            if not ticks:
                return []
            
            ask1 = snapshot.get("ask_price1", 0)
            bid1 = snapshot.get("bid_price1", 0)
            
            active_ticks = []
            for tick in ticks:
                direction = 0
                tick_price = getattr(tick, 'price', 0) if not isinstance(tick, dict) else tick.get('price', 0)
                
                if ask1 > 0 and tick_price >= ask1:
                    direction = 1
                elif bid1 > 0 and tick_price <= bid1:
                    direction = 2
                
                tick_volume = getattr(tick, 'volume', 0) if not isinstance(tick, dict) else tick.get('volume', 0)
                tick_turnover = getattr(tick, 'turnover', 0) if not isinstance(tick, dict) else tick.get('turnover', 0)
                
                active_ticks.append({
                    "tick": {
                        "price": tick_price,
                        "volume": tick_volume,
                        "turnover": tick_turnover,
                        "direction": direction
                    },
                    "snapshot": snapshot
                })
            
            return active_ticks
            
        except Exception as e:
            logger.debug(f"获取逐笔失败 {code}: {e}")
            return []

    def _create_and_send_alert(self, code: str, alert_type: str, tick: Dict, snapshot: Dict) -> None:
        alert = AlertSignal(
            code=code,
            alert_type=alert_type,
            price=tick.get("price", 0),
            volume=tick.get("volume", 0),
            amount=tick.get("turnover", 0),
            timestamp=time.time(),
            stock_name=snapshot.get("stock_name", snapshot.get("name", "")),
            direction=tick.get("direction", 0),
            bid_price1=snapshot.get("bid_price1", 0),
            ask_price1=snapshot.get("ask_price1", 0),
            last_price=snapshot.get("last_price", snapshot.get("now", 0)),
        )
        
        self.shared_storage.add_alert(alert)
        self.stats["total_alerts"] += 1
        
        logger.info(f"[ALERT] {alert_type} {code} {alert.stock_name} "
                   f"价格:{alert.price} 金额:{alert.amount:.0f}")

    def _update_server_status(self) -> None:
        status = {
            "running": self.running,
            "mode": "real" if is_trading_time() else "mock",
            "uptime": int(time.time() - self.stats["start_time"]),
            "stocks_count": len(self.monitored_stocks),
            "total_snapshots": self.stats["total_snapshots"],
            "total_ticks": self.stats["total_ticks"],
            "total_alerts": self.stats["total_alerts"],
        }
        self.shared_storage.update_status(status)

    def _main_loop(self) -> None:
        logger.info(f"主循环启动, 轮询间隔: {self.poll_interval}秒, 批次大小: {self.batch_size}")
        
        while not self.stop_event.is_set():
            try:
                if not is_trading_time():
                    self.stop_event.wait(60)
                    continue
                
                self.fetch_snapshot_batch()
                self._update_server_status()
                self.stop_event.wait(self.poll_interval)
                
            except Exception as e:
                logger.error(f"主循环异常: {e}")
                self.stop_event.wait(1)
        
        logger.info("主循环停止")

    def start(self) -> None:
        if self.running:
            logger.warning("服务器已在运行")
            return
        
        logger.info("=" * 60)
        logger.info("TDX Data Server 启动中...")
        logger.info("=" * 60)
        
        self.load_config()
        self._load_and_save_blocks()
        
        if not self.monitored_stocks:
            logger.error("没有监控股票，退出")
            return
        
        self.running = True
        self.stop_event.clear()
        
        self.main_thread = threading.Thread(target=self._main_loop, daemon=True, name="MainLoop")
        self.main_thread.start()
        
        logger.info("服务器启动成功")

    def stop(self) -> None:
        if not self.running:
            return
        
        logger.info("正在停止服务器...")
        self.running = False
        self.stop_event.set()
        
        if hasattr(self, 'main_thread'):
            self.main_thread.join(timeout=5)
        
        self.conn_pool.close_all()
        logger.info("服务器已停止")

    def get_shared_storage(self):
        return self.shared_storage

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self.running,
            "uptime": int(time.time() - self.stats["start_time"]),
            "stocks_count": len(self.monitored_stocks),
            "batch_size": self.batch_size,
            "current_batch": self.current_batch_idx,
            **self.stats
        }


_server_instance: Optional[TDXDataServer] = None


def get_server() -> Optional[TDXDataServer]:
    return _server_instance


def get_shared_storage_instance():
    if _server_instance:
        return _server_instance.get_shared_storage()
    return None


def main():
    global _server_instance
    
    signal.signal(signal.SIGINT, lambda s, f: _shutdown())
    signal.signal(signal.SIGTERM, lambda s, f: _shutdown())
    
    _server_instance = TDXDataServer(max_connections=3)
    _server_instance.start()
    
    try:
        while _server_instance.running:
            time.sleep(5)
            status = _server_instance.get_status()
            logger.info(
                f"状态: 运行={status['running']}, "
                f"股票数={status['stocks_count']}, "
                f"快照={status['total_snapshots']}, "
                f"预警={status['total_alerts']}"
            )
    except KeyboardInterrupt:
        logger.info("键盘中断")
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
