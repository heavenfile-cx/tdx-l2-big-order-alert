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

    print('测试 ConsumerAPI.get_block_stocks:')
    result = api.get_block_stocks("CC")
    print(f'get_block_stocks("CC"): {result[:10] if result else "EMPTY"}')

    result2 = api.get_block_stocks("GN_创新药")
    print(f'get_block_stocks("GN_创新药"): {result2[:10] if result2 else "EMPTY"}')

    # 检查 _block_to_stocks 内容
    print(f'\nConsumerAPI._block_to_stocks 包含 "CC": {"CC" in api._block_to_stocks}')
    print(f'ConsumerAPI._block_to_stocks 包含 "GN_创新药": {"GN_创新药" in api._block_to_stocks}')
    print(f'Total blocks: {len(api._block_to_stocks)}')

asyncio.run(test())
server.stop()
print('完成')