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

    # 模拟 BlockNameMapper 的调用链
    print("模拟调用链:")

    # 1. "持仓" -> "CC"
    alias = "持仓"
    mapped = "CC"
    print(f"  alias_to_block['{alias}'] = '{mapped}'")

    # 2. 调用 data_source.get_block_stocks("CC")
    result1 = api.get_block_stocks(mapped)
    print(f"  api.get_block_stocks('{mapped}') = {len(result1)} 只")

    # 3. 直接调用 api.get_block_stocks("持仓")
    result2 = api.get_block_stocks("持仓")
    print(f"  api.get_block_stocks('持仓') = {len(result2)} 只")

    # 检查 alias_to_block
    from ddyj_single_file import BlockNameMapper
    mapper = BlockNameMapper()
    print(f"\nalias_to_block['持仓'] = {mapper.alias_to_block.get('持仓', 'NOT FOUND')}")

asyncio.run(test())
server.stop()
print("完成")