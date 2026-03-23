import sys
import time
sys.path.insert(0, '.')

print("等待服务器启动...")
time.sleep(3)

from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio

server = TDXUnifiedServer()
server.start()

async def check():
    await asyncio.sleep(2)
    api = get_consumer_api()

    quote = api.get_batch_quotes(['600468.SH'])
    print(f'600468.SH 数据: {quote}')

    if quote and quote.get('600468.SH'):
        q = quote['600468.SH']
        amount = q.get('amount', 0)
        print(f'成交额: {amount} 元')

asyncio.run(check())
print("完成")