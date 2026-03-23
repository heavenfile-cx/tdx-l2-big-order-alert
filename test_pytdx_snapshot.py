import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("测试 get_market_snapshot 获取600468...")
api = TdxHq_API(auto_retry=True, raise_exception=False)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # 使用 get_market_snapshot
    print("\n1. get_market_snapshot('600468.SH'):")
    data = api.get_market_snapshot('600468.SH')
    print(f"  结果: {data}")

    print("\n2. get_market_snapshot('600468'):")
    data = api.get_market_snapshot('600468')
    print(f"  结果: {data}")

    # 尝试其他方法
    print("\n3. get_security_quotes:")
    try:
        data = api.get_security_quotes([(0, '600468')])
        print(f"  结果: {data}")
    except Exception as e:
        print(f"  错误: {e}")

    api.disconnect()
else:
    print("连接失败!")