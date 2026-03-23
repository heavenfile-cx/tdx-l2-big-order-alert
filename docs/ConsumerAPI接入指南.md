# ConsumerAPI 消费业务接入指南

## 概述

`tdx_unified_server_with_consumer.py` 提供共享内存数据服务，消费业务通过 `ConsumerAPI` 获取股票行情和逐笔数据。

---

## 快速接入（3步）

### Step 1: 导入模块

```python
import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import init_consumer_only
```

### Step 2: 连接服务器

```python
api = init_consumer_only()
if not api:
    raise RuntimeError("无法连接数据服务器，请确保服务器已启动")
```

### Step 3: 调用接口获取数据

```python
# 获取单只股票行情（含板块信息）
quote = api.get_stock_quote("000001.SZ")
if quote:
    print(f"股票: {quote['code']}")
    print(f"最新价: {quote['last_price']}")
    print(f"买一价: {quote['bid_price1']}")
    print(f"卖一价: {quote['ask_price1']}")
    print(f"成交量: {quote['volume']:,}")
    print(f"数据源: {quote['source']}")
    print(f"所属板块: {quote['blocks']}")

# 获取逐笔数据
ticks = api.get_history_ticks("000001.SZ", count=10)
for tick in ticks:
    direction = "买入" if tick['direction'] == 1 else "卖出" if tick['direction'] == 2 else "未知"
    print(f"{tick['time']} {tick['price']} {tick['volume']} {direction}")

# 批量获取
quotes = api.get_batch_quotes(["000001.SZ", "600000.SH", "600036.SH"])
for code, quote in quotes.items():
    if quote:
        print(f"{code}: {quote['last_price']} | 板块: {quote['blocks']}")
```

---

## API 接口详情

### get_stock_quote(code: str)

获取单只股票行情（含板块信息）

**参数:**
- `code`: 股票代码，如 `"000001.SZ"`

**返回:** `Dict` 或 `None`

```python
{
    "code": "000001.SZ",
    "name": "平安银行",
    "last_price": 12.34,      # 最新价
    "open": 12.20,           # 开盘价
    "high": 12.50,           # 最高价
    "low": 12.10,            # 最低价
    "close": 12.34,          # 收盘价
    "volume": 12345678,       # 成交量
    "amount": 1234567890.00, # 成交额
    "bid_price1": 12.33,     # 买一价
    "bid_volume1": 1000,     # 买一量
    "ask_price1": 12.35,     # 卖一价
    "ask_volume1": 2000,     # 卖一量
    "timestamp": "2026-03-22 15:00:30",
    "source": "TQ",          # 数据源: TQ(真实) 或 MOCK(模拟)
    "blocks": ["GN880609", "GN880958"]  # 所属板块列表
}
```

### get_batch_quotes(codes: List[str])

批量获取多只股票行情

**参数:**
- `codes`: 股票代码列表

**返回:** `Dict[str, Dict | None]`

### get_history_ticks(code: str, count: int = 100)

获取逐笔成交

**参数:**
- `code`: 股票代码
- `count`: 返回条数，默认100条

**返回:** `List[Dict]`

```python
[
    {
        "code": "000001.SZ",
        "price": 12.34,
        "volume": 1000,
        "turnover": 12340.00,
        "direction": 1,       # 1=买 2=卖
        "time": "14:30:25.123"
    },
    ...
]
```

### get_market_status()

获取市场状态

**返回:** `Dict`

```python
{
    "timestamp": 1774176265,
    "mode": "mock",          # real 或 mock
    "trading_time": False    # 是否交易时段
}
```

---

## 板块信息说明

### 数据来源

板块数据从通达信缓存文件加载：

| 文件 | 说明 |
|------|------|
| `T0002\hq_cache\infoharbor_block.dat` | 系统板块（行业、概念等） |
| `T0002\blocknew\*.blk` | 自定义板块（自选股、持仓等） |

已加载约 **5896 只股票** 的板块映射数据。

### 板块代码格式

| 前缀 | 来源 | 示例 |
|------|------|------|
| `GN` | 系统板块 | `GN880609`（银行）、`GN880958`（沪深300） |
| 直接名称 | 自定义板块 | `ZXG`（自选股）、`CC`（持仓） |

### 板块监控示例

```python
api = get_consumer_api()

# 获取单只股票的板块
quote = api.get_stock_quote("000001.SZ")
if quote:
    print(f"{quote['name']} 所属板块:")
    for block in quote['blocks']:
        print(f"  - {block}")
```

### 按板块筛选股票

```python
api = get_consumer_api()

# 监控银行板块的异动
BANK_BLOCK = "GN880609"

stocks = ["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"]
quotes = api.get_batch_quotes(stocks)

print("银行板块股票行情:")
for code, quote in quotes.items():
    if quote and BANK_BLOCK in quote['blocks']:
        print(f"  {quote['name']}: {quote['last_price']}")
```

---

## 接入条件

### 前置要求

1. **服务器必须运行**
   - 服务器与消费业务必须在**同一台机器**
   - 服务器: `python tdx_unified_server_with_consumer.py`
   - 共享内存名称: `tdx_l2_shared_mem`

2. **监控的股票**
   - 默认监控: `["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"]`
   - 如需添加股票，修改服务器配置

### 网络/环境

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows |
| Python | 3.x |
| 内存 | 共享内存100MB |
| CPU | 几乎无占用 |

---

## 典型使用场景

### 场景1: 高频交易系统

```python
import time
api = get_consumer_api()

while True:
    quote = api.get_stock_quote("000001.SZ")
    if quote and quote['source'] == 'TQ':  # 只用真实数据
        # 交易逻辑
        if quote['last_price'] < quote['bid_price1']:
            print(f"机会: 价格{quote['last_price']}低于买一价")
    time.sleep(0.1)  # 100ms轮询
```

### 场景2: 监控系统

```python
api = get_consumer_api()
stocks = ["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"]

quotes = api.get_batch_quotes(stocks)
for code, quote in quotes.items():
    if quote:
        print(f"{code}: {quote['last_price']} (成交量: {quote['volume']:,})")
```

### 场景3: 逐笔分析

```python
api = get_consumer_api()

# 获取最近50条逐笔
ticks = api.get_history_ticks("000001.SZ", count=50)

buy_count = sum(1 for t in ticks if t['direction'] == 1)
sell_count = sum(1 for t in ticks if t['direction'] == 2)
buy_volume = sum(t['volume'] for t in ticks if t['direction'] == 1)
sell_volume = sum(t['volume'] for t in ticks if t['direction'] == 2)

print(f"买入笔数: {buy_count}, 卖出笔数: {sell_count}")
print(f"买入量: {buy_volume:,}, 卖出量: {sell_volume:,}")
```

### 场景4: 板块异动监控

```python
api = get_consumer_api()

# 监控所有沪深300成分股的板块异动
HS300_BLOCK = "GN880958"

while True:
    stocks = ["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"]
    quotes = api.get_batch_quotes(stocks)

    print(f"\n[{time.strftime('%H:%M:%S')}] 沪深300异动:")
    for code, quote in quotes.items():
        if quote and HS300_BLOCK in quote['blocks']:
            change = (quote['last_price'] - quote['open']) / quote['open'] * 100
            print(f"  {quote['name']}: {quote['last_price']} ({change:+.2f}%)")

    time.sleep(2)
```

---

## 注意事项

### 数据一致性

- 使用**双缓冲**架构，消费业务读取不会被服务器写入阻塞
- 消费业务始终获得**完整数据**，不会读到中间状态

### 数据延迟

- 服务器采集间隔: **0.1秒** (100ms)
- 真实交易时段使用TQ实时数据
- 非交易时段使用模拟数据

### 多消费业务

- 支持**多个消费业务**同时接入
- 各消费业务独立读取，无竞争

### 错误处理

```python
api = get_consumer_api()
if not api:
    raise RuntimeError("服务器未启动")

quote = api.get_stock_quote("INVALID.SZ")
if not quote:
    print("股票不存在或暂无数据")
else:
    print(quote)
```

---

## 完整示例

```python
#!/usr/bin/env python3
import sys
import time
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import get_consumer_api

def main():
    api = get_consumer_api()
    if not api:
        print("错误: 无法连接数据服务器")
        return

    print("已连接数据服务器，开始监控...\n")

    stocks = ["000001.SZ", "600000.SH", "600036.SH", "000002.SZ"]

    try:
        while True:
            quotes = api.get_batch_quotes(stocks)
            for code, quote in quotes.items():
                if quote:
                    print(f"{quote['name']}({code}): "
                          f"现价={quote['last_price']:.2f} "
                          f"买卖={quote['bid_price1']:.2f}/{quote['ask_price1']:.2f} "
                          f"量={quote['volume']:,} "
                          f"板块={quote['blocks']}")

            status = api.get_market_status()
            print(f"[模式: {status['mode']} | 交易时段: {status['trading_time']}]")
            print("-" * 60)

            time.sleep(2)

    except KeyboardInterrupt:
        print("\n监控停止")

if __name__ == "__main__":
    main()
```
