# 消费业务接入指南

## 概述

本文档说明如何让消费业务程序接入数据服务器，获取实时行情数据和预警信号。

---

## 架构说明

```
┌─────────────────┐     共享内存      ┌─────────────────┐
│  TDXDataServer  │ ───────────────▶ │  消费业务程序    │
│  (数据服务器)    │   alerts[]       │  (您的程序)      │
│                 │   snapshots{}    │                 │
└─────────────────┘                  └─────────────────┘
```

---

## 快速开始

### 1. 导入模块

```python
import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_protocol import AlertSignal, SnapshotData, SharedMemoryProtocol
from tdx_data_server import get_shared_dict
```

### 2. 获取共享内存

```python
shared_dict = get_shared_dict()

if shared_dict is None:
    print("服务器未启动")
    exit(1)
```

### 3. 读取预警信号

```python
alerts = shared_dict.get("alerts", [])
for alert_data in alerts:
    signal = AlertSignal.from_dict(alert_data)
    print(f"[{signal.alert_type}] {signal.code} {signal.stock_name}")
    print(f"  价格: {signal.price}, 金额: {signal.amount}")
```

### 4. 读取快照数据

```python
snapshots = shared_dict.get("snapshots", {})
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

## 完整示例代码

### 示例1: 简单消费者

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简单消费者示例"""

import sys
import time

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_protocol import AlertSignal
from tdx_data_server import get_shared_dict


class SimpleConsumer:
    def __init__(self):
        self.shared_dict = get_shared_dict()
        if self.shared_dict is None:
            raise RuntimeError("服务器未启动，请先运行 python run_server.py")
        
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
        alerts = self.shared_dict.get("alerts", [])
        
        if len(alerts) > self.last_alert_index:
            new_alerts = alerts[self.last_alert_index:]
            
            for alert_data in new_alerts:
                signal = AlertSignal.from_dict(alert_data)
                self._handle_alert(signal)
            
            self.last_alert_index = len(alerts)
    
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

from shared_protocol import AlertSignal
from tdx_data_server import get_shared_dict


FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/your_webhook"
COOLDOWN_SECONDS = 60


class DDYJConsumer:
    def __init__(self, shared_dict):
        self.shared_dict = shared_dict
        self.last_alert_index = 0
        self.cooldown_stocks = {}
        
    def run(self):
        while True:
            try:
                alerts = self.shared_dict.get("alerts", [])
                
                if len(alerts) > self.last_alert_index:
                    new_alerts = alerts[self.last_alert_index:]
                    for alert_data in new_alerts:
                        signal = AlertSignal.from_dict(alert_data)
                        self.process_alert(signal)
                    self.last_alert_index = len(alerts)
                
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
    shared_dict = get_shared_dict()
    if shared_dict is None:
        print("服务器未启动")
        exit(1)
    
    consumer = DDYJConsumer(shared_dict)
    consumer.run()
```

---

## 测试数据生成

### 方法1: 使用模拟数据模式

服务器支持在非交易时段生成模拟数据：

```python
# 在 tdx_data_server.py 中设置
self.data_mode = DataMode.MOCK
```

### 方法2: 手动写入测试数据

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试数据生成器"""

import sys
import time

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from shared_protocol import AlertSignal, SnapshotData, SharedMemoryProtocol
from tdx_data_server import get_shared_dict


def generate_test_alert():
    """生成测试预警信号"""
    alert = AlertSignal(
        code="000001.SZ",
        alert_type="BIG BUY",
        price=12.50,
        volume=500000,
        amount=6250000,
        timestamp=time.time(),
        stock_name="平安银行",
        direction=1,
        bid_price1=12.49,
        ask_price1=12.51,
        last_price=12.50
    )
    return alert


def generate_test_snapshot():
    """生成测试快照"""
    snapshot = SnapshotData(
        code="000001.SZ",
        name="平安银行",
        last_price=12.50,
        open=12.30,
        high=12.60,
        low=12.20,
        volume=10000000,
        amount=125000000,
        bid_price1=12.49,
        bid_volume1=10000,
        ask_price1=12.51,
        ask_volume1=8000,
        timestamp=time.time(),
        up_limit=13.53,
        down_limit=11.07
    )
    return snapshot


def main():
    shared_dict = get_shared_dict()
    
    if shared_dict is None:
        print("服务器未启动，请先运行: python run_server.py")
        return
    
    print("写入测试数据...")
    
    for i in range(5):
        alert = generate_test_alert()
        alert.code = f"00000{i}.SZ"
        alert.stock_name = f"测试股票{i}"
        alert.amount = 5000000 + i * 1000000
        
        SharedMemoryProtocol.add_alert(shared_dict, alert)
        print(f"写入预警: {alert.code} {alert.alert_type} {alert.amount}")
        
        time.sleep(0.5)
    
    snapshot = generate_test_snapshot()
    SharedMemoryProtocol.update_snapshot(shared_dict, "000001.SZ", snapshot)
    print("写入快照: 000001.SZ")
    
    print("\n测试数据写入完成!")
    print(f"预警数量: {len(shared_dict.get('alerts', []))}")
    print(f"快照数量: {len(shared_dict.get('snapshots', {}))}")


if __name__ == "__main__":
    main()
```

---

## API 参考

### SharedMemoryProtocol

```python
# 添加预警信号
SharedMemoryProtocol.add_alert(shared_dict, alert: AlertSignal) -> None

# 更新快照数据
SharedMemoryProtocol.update_snapshot(shared_dict, code: str, snapshot: SnapshotData) -> None

# 获取新预警
SharedMemoryProtocol.get_new_alerts(shared_dict, last_index: int) -> List[dict]

# 更新服务器状态
SharedMemoryProtocol.update_server_status(shared_dict, status: dict) -> None
```

### get_shared_dict()

```python
from tdx_data_server import get_shared_dict

shared_dict = get_shared_dict()
# 返回: multiprocessing.Manager.dict() 或 None
```

---

## 注意事项

1. **服务器必须先启动**: 消费者程序依赖服务器创建的共享内存
2. **时间戳处理**: `timestamp` 是 Unix 时间戳，使用 `time.localtime()` 转换
3. **金额单位**: `amount` 单位是元，显示时建议转换为万元
4. **冷却机制**: 建议实现冷却机制避免重复推送
5. **异常处理**: 共享内存读取可能失败，需要异常处理

---

## 启动顺序

```bash
# 1. 启动服务器
python run_server.py

# 2. 启动消费者 (另一个终端)
python your_consumer.py

# 或使用合并模式
python run_server.py --mode all
```

---

## 故障排查

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| shared_dict 为 None | 服务器未启动 | 先运行 `python run_server.py` |
| alerts 为空 | 没有触发预警 | 检查大单阈值配置 |
| 快照数据为空 | 非交易时段 | 等待交易时段或使用测试数据 |
| 数据不更新 | 服务器停止 | 检查服务器日志 |

---

## 联系支持

如有问题，请查看:
- 开发文档: `DEVELOPMENT.md`
- 问题记录: `ISSUES.md`
- 服务器日志: `tdx_data_server.log`
