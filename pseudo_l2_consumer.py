#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
伪L2逐笔数据消费端
通过快照差值计算"伪逐笔"数据
"""

import os
import sys
import json
import time
import signal
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

DATA_DIR = os.path.join(PROJECT_PATH, "data", "shared")
SNAPSHOTS_FILE = os.path.join(DATA_DIR, "snapshots.json")
STATUS_FILE = os.path.join(DATA_DIR, "status.json")
LOG_FILE = os.path.join(PROJECT_PATH, "data", "pseudo_l2_consumer.log")

running = True

def signal_handler(signum, frame):
    global running
    log(f"收到信号 {signum}，正在停止...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def log(msg: str):
    try:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        print(f"[{timestamp}] {msg}", flush=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {msg}\n")
    except:
        pass


@dataclass
class PseudoTick:
    code: str
    price: float
    volume: int
    amount: float
    direction: int
    time: str
    bid_price1: float
    ask_price1: float
    
    def to_dict(self) -> dict:
        return asdict(self)


class PseudoL2Consumer:
    def __init__(self, 
                 buy_threshold: float = 5000000,
                 sell_threshold: float = 5000000,
                 poll_interval: float = 0.1):
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        self.poll_interval = poll_interval
        
        self.prev_snapshots: Dict[str, dict] = {}
        self.tick_history: Dict[str, List[PseudoTick]] = defaultdict(list)
        self.max_tick_history = 100
        
        self.stats = {
            "start_time": time.time(),
            "total_ticks": 0,
            "total_buy_ticks": 0,
            "total_sell_ticks": 0,
            "total_alerts": 0,
        }
        
        self.alert_callbacks = []
        
    def register_alert_callback(self, callback):
        self.alert_callbacks.append(callback)
    
    def load_snapshots(self) -> Optional[Dict[str, dict]]:
        try:
            if os.path.exists(SNAPSHOTS_FILE):
                with open(SNAPSHOTS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            log(f"加载快照失败: {e}")
        return None
    
    def calculate_pseudo_tick(self, 
                              code: str, 
                              prev_snapshot: dict, 
                              curr_snapshot: dict) -> Optional[PseudoTick]:
        prev_vol = prev_snapshot.get('volume', 0)
        curr_vol = curr_snapshot.get('volume', 0)
        
        vol_change = curr_vol - prev_vol
        if vol_change <= 0:
            return None
        
        prev_amount = prev_snapshot.get('amount', 0)
        curr_amount = curr_snapshot.get('amount', 0)
        amount_change = curr_amount - prev_amount
        
        avg_price = amount_change / vol_change if vol_change > 0 else 0
        
        bid_price1 = curr_snapshot.get('bid_price1', 0)
        ask_price1 = curr_snapshot.get('ask_price1', 0)
        
        direction = 0
        if ask_price1 > 0 and avg_price >= ask_price1:
            direction = 1
        elif bid_price1 > 0 and avg_price <= bid_price1:
            direction = 2
        
        tick = PseudoTick(
            code=code,
            price=round(avg_price, 2),
            volume=vol_change,
            amount=round(amount_change, 2),
            direction=direction,
            time=datetime.now().strftime('%H:%M:%S.%f')[:-3],
            bid_price1=bid_price1,
            ask_price1=ask_price1
        )
        
        return tick
    
    def process_tick(self, tick: PseudoTick):
        self.stats["total_ticks"] += 1
        
        if tick.direction == 1:
            self.stats["total_buy_ticks"] += 1
        elif tick.direction == 2:
            self.stats["total_sell_ticks"] += 1
        
        self.tick_history[tick.code].append(tick)
        if len(self.tick_history[tick.code]) > self.max_tick_history:
            self.tick_history[tick.code] = self.tick_history[tick.code][-self.max_tick_history:]
        
        if tick.direction == 1 and tick.amount >= self.buy_threshold:
            self.trigger_alert(tick, "BIG_BUY")
        elif tick.direction == 2 and tick.amount >= self.sell_threshold:
            self.trigger_alert(tick, "BIG_SELL")
    
    def trigger_alert(self, tick: PseudoTick, alert_type: str):
        self.stats["total_alerts"] += 1
        
        alert_data = {
            "type": alert_type,
            "code": tick.code,
            "price": tick.price,
            "volume": tick.volume,
            "amount": tick.amount,
            "time": tick.time,
            "direction": "买入" if tick.direction == 1 else "卖出"
        }
        
        log(f"预警: {alert_type} {tick.code} 价格:{tick.price} 金额:{tick.amount:.0f} 方向:{alert_data['direction']}")
        
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                log(f"预警回调失败: {e}")
    
    def run(self):
        log("=" * 60)
        log("伪L2逐笔数据消费端启动")
        log(f"买入阈值: {self.buy_threshold}")
        log(f"卖出阈值: {self.sell_threshold}")
        log(f"轮询间隔: {self.poll_interval}秒")
        log("=" * 60)
        
        while running:
            try:
                curr_snapshots = self.load_snapshots()
                if not curr_snapshots:
                    time.sleep(self.poll_interval)
                    continue
                
                for code, curr_snapshot in curr_snapshots.items():
                    if code not in self.prev_snapshots:
                        self.prev_snapshots[code] = curr_snapshot
                        continue
                    
                    prev_snapshot = self.prev_snapshots[code]
                    
                    tick = self.calculate_pseudo_tick(code, prev_snapshot, curr_snapshot)
                    if tick:
                        self.process_tick(tick)
                    
                    self.prev_snapshots[code] = curr_snapshot
                
                time.sleep(self.poll_interval)
                
            except Exception as e:
                log(f"处理异常: {e}")
                time.sleep(1)
        
        log("伪L2逐笔数据消费端已停止")
        self.print_stats()
    
    def print_stats(self):
        elapsed = time.time() - self.stats["start_time"]
        log("=" * 60)
        log("统计信息:")
        log(f"运行时间: {elapsed:.0f}秒")
        log(f"总tick数: {self.stats['total_ticks']}")
        log(f"买入tick: {self.stats['total_buy_ticks']}")
        log(f"卖出tick: {self.stats['total_sell_ticks']}")
        log(f"预警次数: {self.stats['total_alerts']}")
        log("=" * 60)
    
    def get_tick_history(self, code: str, count: int = 10) -> List[PseudoTick]:
        ticks = self.tick_history.get(code, [])
        return ticks[-count:] if len(ticks) > count else ticks
    
    def get_stats(self) -> dict:
        return {
            **self.stats,
            "elapsed_time": time.time() - self.stats["start_time"]
        }


def feishu_alert(alert_data: dict):
    try:
        import requests
        webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/28c4cf2b-9e4e-4093-a06e-42f5bed113e4"
        
        msg = f"预警: {alert_data['type']} {alert_data['code']} 价格:{alert_data['price']} 金额:{alert_data['amount']:.0f} 方向:{alert_data['direction']}"
        
        data = {"msg_type": "text", "content": {"text": msg}}
        requests.post(webhook, json=data, timeout=5)
    except Exception as e:
        log(f"飞书推送失败: {e}")


def main():
    consumer = PseudoL2Consumer(
        buy_threshold=5000000,
        sell_threshold=5000000,
        poll_interval=0.1
    )
    
    consumer.register_alert_callback(feishu_alert)
    
    consumer.run()


if __name__ == "__main__":
    main()
