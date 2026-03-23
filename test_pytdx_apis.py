import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("测试不同的API获取股票列表...")
api = TdxHq_API(auto_retry=True)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # 测试 get_security_list 的正确用法
    # market参数: 0=深圳, 1=上海
    # 但返回的是分类信息，不是股票列表

    # 尝试获取所有股票 - 使用不同方法
    print("\n1. get_security_list (0, 0):")
    data = api.get_security_list(0, 0)
    print(f"  返回: {len(data) if data else 0} 条")

    print("\n2. get_security_list (1, 0):")
    data = api.get_security_list(1, 0)
    print(f"  返回: {len(data) if data else 0} 条")

    # 尝试 get_instrument_info 获取单个股票信息
    print("\n3. get_instrument_info (600468):")
    try:
        data = api.get_instrument_info(1, 600468)  # market=1 for SH
        print(f"  结果: {data}")
    except Exception as e:
        print(f"  错误: {e}")

    # 尝试 get_instrument_quote 获取报价
    print("\n4. get_instrument_quote:")
    try:
        data = api.get_instrument_quote("600468.SH")
        print(f"  结果: {data}")
    except Exception as e:
        print(f"  错误: {e}")

    api.disconnect()
else:
    print("连接失败!")