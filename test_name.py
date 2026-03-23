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

async def test():
    await asyncio.sleep(2)

    api = get_consumer_api()
    stocks = ['002370.SZ', '002625.SZ']
    quotes = api.get_batch_quotes(stocks)
    print('股票名称测试:')
    for code, quote in quotes.items():
        if quote:
            print(f'  {code}: {quote.get("name")}')

asyncio.run(test())
server.stop()
print('完成')