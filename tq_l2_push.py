# -*- coding: utf-8 -*-
"""
天勤TQ策略：L2数据实时推送到服务
将天勤的L2十档行情推送到本地服务，供Trade CN使用
"""
import time
import requests

# ========== 配置参数 ==========
# 天勤主要支持期货/期权
# 使用正确的合约代码格式
TARGET_STOCKS = ["CFFEX.IM2506", "SHFE.hc2506"]  # 中证500股指期货、热卷
TRADE_CN_URL = "http://127.0.0.1:5000/receive_l2_data"

TQ_AUTH = "13143444646,Cx751208"  # 天勤账户,密码 (用逗号分隔)

print("=" * 50)
print("天勤L2数据推送服务")
print("=" * 50)

try:
    import tqsdk
    print("天勤SDK已导入")
except ImportError:
    print("错误: 未安装天勤SDK，请运行: pip install tqsdk")
    exit(1)

# ========== 初始化 ==========
api = tqsdk.TqApi(auth=TQ_AUTH)
print(f"已连接到天勤API (账户: {TQ_AUTH.split(',')[0]})")

# 订阅行情
quote_list = {}
for code in TARGET_STOCKS:
    try:
        quote_list[code] = api.get_quote(code)
        print(f"已订阅: {code}")
    except Exception as e:
        print(f"订阅失败 {code}: {e}")

print(f"\n开始推送L2数据到: {TRADE_CN_URL}")
print("按 Ctrl+C 停止\n")

# ========== 主循环：实时推送 ==========
push_count = 0
last_data = {}

try:
    while True:
        api.wait_update()
        
        for code, quote in quote_list.items():
            # 获取当前数据
            try:
                # 强制获取最新数据
                current_price = quote.last_price
                current_data = {
                    "code": code,
                    "time": time.strftime("%H:%M:%S"),
                    "latest_price": current_price if current_price else 0,
                    "open": quote.open if quote.open else 0,
                    "high": quote.high if quote.high else 0,
                    "low": quote.low if quote.low else 0,
                    "volume": int(quote.volume) if quote.volume else 0,
                    "amount": float(quote.amount) if quote.amount else 0,
                }
                
                # 十档数据
                for i in range(1, 11):
                    current_data[f"bid{i}"] = getattr(quote, f'bid_price{i}', 0) or 0
                    current_data[f"bid{i}_vol"] = int(getattr(quote, f'bid_volume{i}', 0) or 0)
                    current_data[f"ask{i}"] = getattr(quote, f'ask_price{i}', 0) or 0
                    current_data[f"ask{i}_vol"] = int(getattr(quote, f'ask_volume{i}', 0) or 0)
                
                # 检查是否有变化，或者每5秒强制推送一次
                is_changed = api.is_changing(quote)
                should_push = is_changed or (push_count % 100 == 0 and push_count > 0)
                
                if should_push and current_price and current_price > 0:
                    # 推送到服务
                    try:
                        r = requests.post(TRADE_CN_URL, json=current_data, timeout=0.5)
                        push_count += 1
                        if push_count % 20 == 1:
                            print(f"[{code}] 推送成功! 价格:{current_data['latest_price']} (已推送{push_count}次)")
                    except Exception as e:
                        pass
                        
            except Exception as e:
                print(f"获取数据失败 {code}: {e}")
        
        time.sleep(0.1)

except KeyboardInterrupt:
    print(f"\n\n服务已停止，共推送 {push_count} 次数据")
except Exception as e:
    print(f"\n错误: {e}")
finally:
    api.close()
