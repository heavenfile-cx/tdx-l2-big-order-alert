import sys
sys.path.insert(0, '.')
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio

server = TDXUnifiedServer()
server.start()

async def check():
    await asyncio.sleep(2)

    api = get_consumer_api()

    # 检查600468的实时数据
    quote = api.get_batch_quotes(['600468.SH'])
    print(f'600468.SH 数据: {quote}')

    # 检查监控股票列表
    print(f'服务器监控股票数: {len(server.monitor_stocks)}')
    print(f'前10只: {server.monitor_stocks[:10]}')

    if '600468.SH' in server.monitor_stocks or '600468.SZ' in server.monitor_stocks:
        print('600468 在监控列表中!')
    else:
        print('600468 不在监控列表中!')

asyncio.run(check())
print("按 Ctrl+C 停止服务器")
input()
