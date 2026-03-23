# 对话记录摘要

## 背景
用户需要开发一个大单预警系统，基于ConsumerAPI获取数据，支持板块表达式（AND逻辑），触发预警后发送飞书通知和通达信TQ信号列表消息。

## 已验证功能 ✅

### 1. 板块AND表达式解析
- `持仓 且 创新药` → 正确解析出交集股票
- `持仓 且 无人机` → 正确解析出交集股票

### 2. 数据接收
- data_received 正常计数
- 跨线程调用已修复

### 3. 大单预警判定
- 成交额阈值：500,000元
- 冷却时间：300秒

### 4. 飞书通知
- **已正常工作** ✅

### 5. 服务器7位数代码问题
- 已修复：`_normalize_code` 取后6位

### 6. 通达信TQ信号列表
- **架构**：Python写入TQ标准CSV格式 → 通达信TQ策略读取CSV → 推送信号列表
- `ddyj_single_file.py` → 写入CSV → `ddyj_csv_monitor.py` → TQ信号列表

## 已解决问题 ✅

### TQ框架初始化问题
**问题**：`local_tdx_tq_proxy.py` 运行时TQ初始化失败
**原因**：TQ框架(`tqcenter`)只能在通达信量化环境下运行
**解决方案**：改为写入CSV文件 + CSV监控策略

## 当前问题 ❌

### TQ信号列表接口问题
**问题**：TQ框架的`send_signal()`方法不存在，无法直接发送信号到信号列表

**尝试过的方法**：
1. `send_signal()` - 属性不存在
2. `send_warn()` - 需要股票代码格式，测试失败
3. `send_message()` - 调用成功，但消息不显示在信号列表
4. `send_bt_data()` - 未充分测试

**结论**：TQ框架的接口文档不明确，需要进一步研究正确的调用方式

**解决方案**：继续研究TQ接口，或使用飞书通知作为主要方式

## 下一步
1. 解决"持仓"等自定义板块无法加载问题（使用系统板块或提供block.dat）
2. 启动 `ddyj_csv_monitor.py` 监控CSV文件
3. 验证完整预警流程（飞书通知 + TQ信号CSV）

## 关键文件
- 主程序：`ddyj_single_file.py`
- CSV监控策略：`ddyj_csv_monitor.py`
- 服务器：`tdx_unified_server_with_consumer.py`
- 开发日志：`DEVELOPMENT_LOG.md`
- 对话摘要：`CONVERSATION_SUMMARY.md`
