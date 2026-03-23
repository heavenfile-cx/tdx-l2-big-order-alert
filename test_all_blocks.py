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

    # 获取所有板块
    all_blocks = api.get_all_blocks()
    print(f"总板块数: {len(all_blocks)}")
    print("\n板块列表 (前30个):")
    for i, (name, stocks) in enumerate(list(all_blocks.items())[:30]):
        print(f"  {name}: {len(stocks)} 只")

    # 搜索包含关键词的板块
    keywords = ["持仓", "自选", "绿色", "储能", "风电", "光伏", "虚拟", "半导体", "异动", "回调"]
    print("\n搜索关键词:")
    for kw in keywords:
        for name in all_blocks.keys():
            if kw in name:
                print(f"  找到: {name} -> {len(all_blocks[name])} 只")

asyncio.run(test())
server.stop()
print("\n完成")