import sys
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio

server = TDXUnifiedServer()
server.start()

async def test():
    await asyncio.sleep(2)

    api = get_consumer_api()

    print('ConsumerAPI 测试:')
    cc_stocks = api.get_block_stocks("CC")
    print(f'CC: {cc_stocks}')

    chuangxin_stocks = api.get_block_stocks("GN_创新药")
    print(f'GN_创新药: {chuangxin_stocks[:10]}')

    # 检查 api.block_loader 是否存在
    print(f'\napi.block_loader: {api.block_loader}')
    if api.block_loader:
        loader_cc = api.block_loader.get_block_stocks("CC")
        print(f'block_loader.get_block_stocks("CC"): {loader_cc}')

asyncio.run(test())
server.stop()
print('完成')