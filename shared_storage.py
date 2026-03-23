#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
共享存储管理 - 基于文件的跨进程共享

支持独立进程访问，无需父子进程关系
"""

import os
import json
import time
import threading
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict


SHARED_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\shared"
ALERTS_FILE = os.path.join(SHARED_DIR, "alerts.json")
SNAPSHOTS_FILE = os.path.join(SHARED_DIR, "snapshots.json")
STATUS_FILE = os.path.join(SHARED_DIR, "status.json")
BLOCKS_FILE = os.path.join(SHARED_DIR, "blocks.json")
LOCK_FILE = os.path.join(SHARED_DIR, ".lock")


def ensure_shared_dir():
    if not os.path.exists(SHARED_DIR):
        os.makedirs(SHARED_DIR)


@dataclass
class AlertSignal:
    code: str
    alert_type: str
    price: float
    volume: int
    amount: float
    timestamp: float
    stock_name: str = ""
    direction: int = 0
    bid_price1: float = 0.0
    ask_price1: float = 0.0
    last_price: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AlertSignal":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in d.items() if k in valid_fields})


@dataclass
class SnapshotData:
    code: str
    name: str = ""
    last_price: float = 0.0
    open: float = 0.0
    high: float = 0.0
    low: float = 0.0
    volume: int = 0
    amount: float = 0.0
    bid_price1: float = 0.0
    bid_volume1: int = 0
    ask_price1: float = 0.0
    ask_volume1: int = 0
    timestamp: float = 0.0
    up_limit: float = 0.0
    down_limit: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SnapshotData":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in d.items() if k in valid_fields})


class FileLock:
    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout
        self.lock_file = LOCK_FILE
    
    def __enter__(self):
        start = time.time()
        while True:
            try:
                fd = os.open(self.lock_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return self
            except FileExistsError:
                if time.time() - start > self.timeout:
                    raise TimeoutError("获取文件锁超时")
                time.sleep(0.01)
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            os.remove(self.lock_file)
        except:
            pass


class SharedStorage:
    ALERTS_MAX_COUNT = 1000
    
    def __init__(self):
        ensure_shared_dir()
        self._lock = threading.Lock()
        self._init_files()
    
    def _init_files(self):
        if not os.path.exists(ALERTS_FILE):
            self._write_json(ALERTS_FILE, [])
        if not os.path.exists(SNAPSHOTS_FILE):
            self._write_json(SNAPSHOTS_FILE, {})
        if not os.path.exists(STATUS_FILE):
            self._write_json(STATUS_FILE, {"running": False})
        if not os.path.exists(BLOCKS_FILE):
            self._write_json(BLOCKS_FILE, {})
    
    def _read_json(self, filepath: str) -> Any:
        try:
            with FileLock():
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except FileNotFoundError:
            return None
        except json.JSONDecodeError:
            return None
        except Exception:
            return None
    
    def _write_json(self, filepath: str, data: Any) -> bool:
        try:
            with FileLock():
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                return True
        except Exception:
            return False
    
    def add_alert(self, alert: AlertSignal) -> bool:
        with self._lock:
            alerts = self._read_json(ALERTS_FILE) or []
            alerts.append(alert.to_dict())
            if len(alerts) > self.ALERTS_MAX_COUNT:
                alerts = alerts[-self.ALERTS_MAX_COUNT:]
            return self._write_json(ALERTS_FILE, alerts)
    
    def get_alerts(self) -> List[Dict]:
        return self._read_json(ALERTS_FILE) or []
    
    def get_new_alerts(self, last_index: int) -> List[Dict]:
        alerts = self.get_alerts()
        if last_index >= len(alerts):
            return []
        return alerts[last_index:]
    
    def update_snapshot(self, code: str, snapshot: SnapshotData) -> bool:
        with self._lock:
            snapshots = self._read_json(SNAPSHOTS_FILE) or {}
            snapshots[code] = snapshot.to_dict()
            return self._write_json(SNAPSHOTS_FILE, snapshots)
    
    def get_snapshots(self) -> Dict[str, Dict]:
        return self._read_json(SNAPSHOTS_FILE) or {}
    
    def get_snapshot(self, code: str) -> Optional[Dict]:
        snapshots = self.get_snapshots()
        return snapshots.get(code)
    
    def update_status(self, status: Dict[str, Any]) -> bool:
        status["last_update"] = time.time()
        return self._write_json(STATUS_FILE, status)
    
    def get_status(self) -> Dict[str, Any]:
        return self._read_json(STATUS_FILE) or {"running": False}
    
    def update_blocks(self, blocks: Dict[str, List[str]]) -> bool:
        with self._lock:
            data = {
                "blocks": blocks,
                "last_update": time.time()
            }
            return self._write_json(BLOCKS_FILE, data)
    
    def get_blocks(self) -> Dict[str, List[str]]:
        data = self._read_json(BLOCKS_FILE) or {}
        return data.get("blocks", {})
    
    def get_block_stocks(self, block_name: str) -> List[str]:
        blocks = self.get_blocks()
        return blocks.get(block_name, [])
    
    def get_all_block_names(self) -> List[str]:
        blocks = self.get_blocks()
        return list(blocks.keys())
    
    def clear_all(self) -> bool:
        self._write_json(ALERTS_FILE, [])
        self._write_json(SNAPSHOTS_FILE, {})
        return True


_shared_storage: Optional[SharedStorage] = None


def get_shared_storage() -> SharedStorage:
    global _shared_storage
    if _shared_storage is None:
        _shared_storage = SharedStorage()
    return _shared_storage
