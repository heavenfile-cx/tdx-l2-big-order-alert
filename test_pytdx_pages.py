import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("测试pytdx分页获取...")
api = TdxHq_API(auto_retry=True)
if api.connect('124.71.187.122', 7709):
    print("连接成功!")

    # 获取全市场股票 - 扩大分页范围
    stocks = []
    for market in [0, 1]:
        print(f"\n市场 {'SH' if market == 1 else 'SZ'}:")
        page = 0
        while page < 100:  # 扩大分页范围
            data = api.get_security_list(market, page)
            if not data:
                print(f"  page {page}: 无数据，停止")
                break
            print(f"  page {page}: {len(data)} 只")
            for s in data:
                code = s.get('code', '')
                if code:
                    stocks.append(f"{code}.{'SH' if market == 1 else 'SZ'}")
            if len(data) < 100:
                break
            page += 1

    print(f"\n全市场股票数: {len(stocks)}")

    found = False
    for s in stocks:
        if '600468' in s:
            print(f"找到: {s}")
            found = True

    if not found:
        print("600468 不在列表中!")

    api.disconnect()
else:
    print("连接失败!")