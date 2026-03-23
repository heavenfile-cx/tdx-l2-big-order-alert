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

    # 直接测试 CC
    print("直接测试 CC:")
    cc = api.get_block_stocks("CC")
    print(f"  CC: {len(cc)} 只 - {cc[:5] if cc else 'EMPTY'}")

    # 检查所有板块名
    all_blocks = api.get_all_blocks()
    print(f"\n搜索 CC/持仓:")
    for name in all_blocks.keys():
        if "CC" in name.upper() or "持仓" in name:
            print(f"  {name}: {len(all_blocks[name])} 只")

asyncio.run(test())
server.stop()
print("完成")