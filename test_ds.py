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

    from ddyj_single_file import ConsumerDataSource

    ds = ConsumerDataSource()
    ds.connect()

    print("ConsumerDataSource 测试:")
    result = ds.get_block_stocks("CC")
    print(f"  get_block_stocks('CC') = {len(result)} 只")

    result2 = ds.get_block_stocks("GN_绿色电力")
    print(f"  get_block_stocks('GN_绿色电力') = {len(result2)} 只")

    ds.disconnect()

asyncio.run(test())
server.stop()
print("完成")