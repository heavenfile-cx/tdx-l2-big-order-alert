import sys
sys.path.insert(0, '.')
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio

server = TDXUnifiedServer()
server.start()

async def check():
    await asyncio.sleep(2)
    api = get_consumer_api()

    quote = api.get_batch_quotes(['600468.SH'])
    print('600468.SH 数据:', quote)

    if quote and '600468.SH' in quote:
        q = quote['600468.SH']
        amount = q.get('amount', 0)
        price = q.get('price', 0)
        print(f'成交额: {amount}')
        print(f'价格: {price}')

asyncio.run(check())
server.stop()