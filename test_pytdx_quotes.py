import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("测试 get_security_quotes 获取600468...")
api = TdxHq_API(auto_retry=True, raise_exception=False)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # get_security_quotes 格式: [(market, code), ...]
    # market: 0=深圳, 1=上海
    print("\n1. get_security_quotes([(1, '600468')]):")
    try:
        data = api.get_security_quotes([(1, '600468')])
        print(f"  结果: {data}")
    except Exception as e:
        print(f"  错误: {e}")

    # 也试试代码格式
    print("\n2. get_security_quotes([(1, '600468.SH')]):")
    try:
        data = api.get_security_quotes([(1, '600468.SH')])
        print(f"  结果: {data}")
    except Exception as e:
        print(f"  错误: {e}")

    api.disconnect()
else:
    print("连接失败!")