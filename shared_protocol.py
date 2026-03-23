import json
import time
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any, Optional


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


@dataclass
class TickData:
    code: str
    price: float
    volume: int
    turnover: float
    direction: int
    time: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TickData":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in d.items() if k in valid_fields})


class SharedMemoryProtocol:
    ALERTS_MAX_COUNT = 1000
    SNAPSHOTS_MAX_COUNT = 500
    
    @staticmethod
    def create_shared_dict() -> Dict[str, Any]:
        return {
            "last_update": 0.0,
            "alerts": [],
            "snapshots": {},
            "server_status": {
                "running": False,
                "mode": "real",
                "uptime": 0,
                "stocks_count": 0,
            }
        }
    
    @staticmethod
    def add_alert(shared_dict: Dict[str, Any], alert: AlertSignal) -> None:
        alerts = shared_dict.get("alerts", [])
        alerts.append(alert.to_dict())
        if len(alerts) > SharedMemoryProtocol.ALERTS_MAX_COUNT:
            alerts = alerts[-SharedMemoryProtocol.ALERTS_MAX_COUNT:]
        shared_dict["alerts"] = alerts
        shared_dict["last_update"] = time.time()
    
    @staticmethod
    def update_snapshot(shared_dict: Dict[str, Any], code: str, snapshot: SnapshotData) -> None:
        snapshots = shared_dict.get("snapshots", {})
        snapshots[code] = snapshot.to_dict()
        if len(snapshots) > SharedMemoryProtocol.SNAPSHOTS_MAX_COUNT:
            codes_to_remove = list(snapshots.keys())[:-SharedMemoryProtocol.SNAPSHOTS_MAX_COUNT]
            for c in codes_to_remove:
                del snapshots[c]
        shared_dict["snapshots"] = snapshots
        shared_dict["last_update"] = time.time()
    
    @staticmethod
    def get_new_alerts(shared_dict: Dict[str, Any], last_index: int) -> List[Dict[str, Any]]:
        alerts = shared_dict.get("alerts", [])
        if last_index >= len(alerts):
            return []
        return alerts[last_index:]
    
    @staticmethod
    def update_server_status(shared_dict: Dict[str, Any], status: Dict[str, Any]) -> None:
        shared_dict["server_status"] = status
        shared_dict["last_update"] = time.time()
