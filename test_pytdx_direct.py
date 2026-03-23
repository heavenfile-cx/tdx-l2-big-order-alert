import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("检查get_security_list返回的数据...")
api = TdxHq_API(auto_retry=True)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # 检查SH市场page 0
    print("\nSH市场 page 0:")
    data = api.get_security_list(1, 0)
    print(f"返回数量: {len(data) if data else 0}")
    if data:
        for s in data[:5]:
            print(f"  {s}")

    # 检查SZ市场page 0的前几只
    print("\nSZ市场 page 0:")
    data = api.get_security_list(0, 0)
    print(f"返回数量: {len(data) if data else 0}")
    if data:
        for s in data[:5]:
            print(f"  {s}")

    # 直接查询600468
    print("\n直接查询600468:")
    data = api.get_security_quote([(1, '600468')])
    print(f"结果: {data}")

    api.disconnect()
else:
    print("连接失败!")