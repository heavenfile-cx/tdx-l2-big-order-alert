# 消费业务接入指南

## 概述

本文档说明如何让消费业务程序接入数据服务器，获取实时行情数据和预警信号。

---

## 架构说明

```
┌─────────────────┐     文件共享存储    ┌─────────────────┐
│  TDXDataServer  │ ───────────────▶ │  消费业务程序    │
│  (数据服务器)    │   data/shared/    │  (您的程序)      │
│                 │   - alerts.json   │                 │
│                 │   - snapshots.json│                 │
└─────────────────┘                  └─────────────────┘
```

**关键优势**: 支持独立进程访问，无需父子进程关系

---

## 快速开始

### 1. 导入模块

```python
import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_storage import AlertSignal, SnapshotData, get_shared_storage
```

### 2. 获取共享存储

```python
storage = get_shared_storage()
```

### 3. 读取预警信号

```python
alerts = storage.get_alerts()
for alert_data in alerts:
    signal = AlertSignal.from_dict(alert_data)
    print(f"[{signal.alert_type}] {signal.code} {signal.stock_name}")
    print(f"  价格: {signal.price}, 金额: {signal.amount}")
```

### 4. 读取快照数据

```python
snapshots = storage.get_snapshots()
for code, snapshot_data in snapshots.items():
    snapshot = SnapshotData.from_dict(snapshot_data)
    print(f"{code}: {snapshot.last_price}")
```

---

## 数据结构

### AlertSignal (预警信号)

| 字段 | 类型 | 说明 |
|------|------|------|
| code | str | 股票代码 (如 "000001.SZ") |
| alert_type | str | 预警类型: "BIG BUY" / "BIG SELL" |
| price | float | 成交价格 |
| volume | int | 成交量 (股) |
| amount | float | 成交金额 (元) |
| timestamp | float | 时间戳 |
| stock_name | str | 股票名称 |
| direction | int | 方向: 1=买入, 2=卖出 |
| bid_price1 | float | 买一价 |
| ask_price1 | float | 卖一价 |
| last_price | float | 最新价 |

### SnapshotData (快照数据)

| 字段 | 类型 | 说明 |
|------|------|------|
| code | str | 股票代码 |
| name | str | 股票名称 |
| last_price | float | 最新价 |
| open | float | 开盘价 |
| high | float | 最高价 |
| low | float | 最低价 |
| volume | int | 成交量 |
| amount | float | 成交额 |
| bid_price1 | float | 买一价 |
| bid_volume1 | int | 买一量 |
| ask_price1 | float | 卖一价 |
| ask_volume1 | int | 卖一量 |
| timestamp | float | 时间戳 |
| up_limit | float | 涨停价 |
| down_limit | float | 跌停价 |

---

## 共享文件位置

```
data/shared/
├── alerts.json     # 预警信号列表
├── snapshots.json  # 快照数据
├── status.json     # 服务器状态
└── .lock           # 文件锁
```

---

## 完整示例代码

### 示例1: 简单消费者

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简单消费者示例"""

import sys
import time

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_storage import AlertSignal, get_shared_storage


class SimpleConsumer:
    def __init__(self):
        self.storage = get_shared_storage()
        self.last_alert_index = 0
        print("消费者初始化成功")
    
    def run(self):
        """主循环"""
        print("开始监听预警信号...")
        
        while True:
            try:
                self._process_new_alerts()
                time.sleep(0.01)
            except KeyboardInterrupt:
                print("停止监听")
                break
            except Exception as e:
                print(f"处理异常: {e}")
                time.sleep(1)
    
    def _process_new_alerts(self):
        """处理新的预警信号"""
        new_alerts = self.storage.get_new_alerts(self.last_alert_index)
        
        for alert_data in new_alerts:
            signal = AlertSignal.from_dict(alert_data)
            self._handle_alert(signal)
        
        self.last_alert_index += len(new_alerts)
    
    def _handle_alert(self, signal: AlertSignal):
        """处理单个预警信号"""
        direction = "买入" if signal.direction == 1 else "卖出"
        amount_wan = signal.amount / 10000
        
        print(f"\n{'='*50}")
        print(f"[预警] {signal.alert_type}")
        print(f"  股票: {signal.code} {signal.stock_name}")
        print(f"  方向: {direction}")
        print(f"  价格: {signal.price}")
        print(f"  金额: {amount_wan:.2f}万")
        print(f"  时间: {time.strftime('%H:%M:%S', time.localtime(signal.timestamp))}")
        print(f"{'='*50}\n")


if __name__ == "__main__":
    consumer = SimpleConsumer()
    consumer.run()
```

### 示例2: 带冷却和推送的消费者

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""完整消费者示例 - 包含冷却和飞书推送"""

import sys
import time
import requests

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_storage import AlertSignal, get_shared_storage


FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/your_webhook"
COOLDOWN_SECONDS = 60


class DDYJConsumer:
    def __init__(self):
        self.storage = get_shared_storage()
        self.last_alert_index = 0
        self.cooldown_stocks = {}
        
    def run(self):
        while True:
            try:
                new_alerts = self.storage.get_new_alerts(self.last_alert_index)
                
                for alert_data in new_alerts:
                    signal = AlertSignal.from_dict(alert_data)
                    self.process_alert(signal)
                
                self.last_alert_index += len(new_alerts)
                time.sleep(0.01)
            except Exception as e:
                print(f"消费者异常: {e}")
                time.sleep(1)
    
    def process_alert(self, signal: AlertSignal):
        """处理预警信号"""
        now = time.time()
        
        if signal.code in self.cooldown_stocks:
            if now < self.cooldown_stocks[signal.code]:
                print(f"[冷却中] {signal.code}")
                return
        
        self._send_alert(signal)
        self.cooldown_stocks[signal.code] = now + COOLDOWN_SECONDS
    
    def _send_alert(self, signal: AlertSignal):
        """发送预警"""
        direction = "买入" if signal.direction == 1 else "卖出"
        amount_wan = signal.amount / 10000
        
        msg = f"[{signal.alert_type}] {signal.code} {signal.stock_name}\n"
        msg += f"方向: {direction}\n"
        msg += f"价格: {signal.price}\n"
        msg += f"金额: {amount_wan:.2f}万"
        
        print(msg)
        self._send_feishu(msg)
    
    def _send_feishu(self, msg: str):
        """发送飞书消息"""
        try:
            data = {"msg_type": "text", "content": {"text": msg}}
            requests.post(FEISHU_WEBHOOK, json=data, timeout=5)
        except Exception as e:
            print(f"飞书推送失败: {e}")


if __name__ == "__main__":
    consumer = DDYJConsumer()
    consumer.run()
```

---

## 测试数据生成

在非交易时段，可以使用测试数据生成器：

```bash
python test_data_generator.py
```

---

## API 参考

### SharedStorage

```python
storage = get_shared_storage()

# 预警信号
storage.add_alert(alert: AlertSignal) -> bool
storage.get_alerts() -> List[Dict]
storage.get_new_alerts(last_index: int) -> List[Dict]

# 快照数据
storage.update_snapshot(code: str, snapshot: SnapshotData) -> bool
storage.get_snapshots() -> Dict[str, Dict]
storage.get_snapshot(code: str) -> Optional[Dict]

# 服务器状态
storage.update_status(status: Dict) -> bool
storage.get_status() -> Dict

# 清理
storage.clear_all() -> bool
```

---

## 注意事项

1. **服务器必须先启动**: 消费者程序依赖服务器创建的共享文件
2. **时间戳处理**: `timestamp` 是 Unix 时间戳，使用 `time.localtime()` 转换
3. **金额单位**: `amount` 单位是元，显示时建议转换为万元
4. **冷却机制**: 建议实现冷却机制避免重复推送
5. **异常处理**: 文件读取可能失败，需要异常处理

---

## 启动顺序

```bash
# 1. 启动服务器
python run_server.py

# 2. 启动消费者 (另一个终端)
python your_consumer.py
```

---

## 故障排查

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 无法导入模块 | 路径未设置 | 添加 `sys.path.insert(0, ...)` |
| alerts 为空 | 没有触发预警 | 检查大单阈值配置或使用测试数据 |
| 快照数据为空 | 非交易时段 | 等待交易时段或使用测试数据 |
| 文件读取失败 | 服务器未启动 | 先运行 `python run_server.py` |

---

## 联系支持

如有问题，请查看:
- 项目说明书: `README.md`
- 开发文档: `DEVELOPMENT.md`
- 问题记录: `ISSUES.md`
