import sys
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio
import logging

logging.basicConfig(level=logging.ERROR)

server = TDXUnifiedServer()
server.start()

async def test_alert():
    await asyncio.sleep(1)

    from ddyj_single_file import DDYJSystem

    system = DDYJSystem()
    if not await system.initialize():
        print('系统初始化失败!')
        return

    print(f'初始化成功, 监控股票数: {len(system.subscribe_stocks)}')

    # 直接测试一次实时数据
    api = get_consumer_api()
    stocks = list(system.subscribe_stocks)
    print(f'获取股票: {stocks}')
    quotes = api.get_batch_quotes(stocks)
    for code, quote in quotes.items():
        if quote:
            print(f'{code}: amount={quote.get("amount")}, price={quote.get("price")}')

    await system.shutdown()
    print('系统已关闭')

asyncio.run(test_alert())
server.stop()
print('完成')