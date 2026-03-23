# Redis数据模型设计

## 数据结构

### 1. 股票实时行情 (hash)
```
Key: market:stock:{code}
Fields:
- last_price: 最新价
- open: 开盘价
- high: 最高价
- low: 最低价
- volume: 成交量
- amount: 成交额
- bid_price1~5: 买一~买五价
- ask_price1~5: 卖一~卖五价
- bid_volume1~5: 买一~买五量
- ask_volume1~5: 卖一~卖五量
- update_time: 更新时间戳
```

### 2. 逐笔成交 (list)
```
Key: ticks:{code}
Value: JSON数组，每条:
{
  "time": "14:30:25",
  "price": 10.5,
  "volume": 1000,
  "amount": 10500,
  "direction": 1  # 1=买, 2=卖, 0=未知
}
保留最近500条
```

### 3. 监控股票列表 (set)
```
Key: monitor:stocks
Value: 股票代码集合 ["000001.SZ", "600000.SH", ...]
```

### 4. 系统状态 (string)
```
Key: system:status
Value: "running" | "stopped"
```

### 5. 最后更新时间 (string)
```
Key: system:last_update
Value: 时间戳
```

## 更新频率
- 行情快照: 3秒更新一次
- 逐笔数据: 实时推送

## 多策略支持
- 策略从Redis读取数据，各自独立判断
- 数据采集服务只负责采集，不做策略判断
