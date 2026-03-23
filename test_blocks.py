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

    # 测试各个板块
    blocks = [
        "持仓",
        "策略自选",
        "前高异动",
        "放量回调",
        "绿色电力",
        "储能",
        "光伏",
        "虚拟电厂",
        "风电",
        "半导体",
    ]

    print("板块股票数量测试:")
    for block in blocks:
        stocks = api.get_block_stocks(block)
        print(f"  {block}: {len(stocks)} 只")

    print("\n板块组合测试:")
    # 读取配置文件测试
    config_file = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\config\monitored_blocks.txt"
    with open(config_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # 简单测试 AND 逻辑
            if '且' in line:
                parts = line.split('且')
                all_stocks = None
                for part in parts:
                    part = part.strip()
                    stocks = api.get_block_stocks(part)
                    if all_stocks is None:
                        all_stocks = set(stocks)
                    else:
                        all_stocks &= set(stocks)
                result_count = len(all_stocks) if all_stocks else 0
                print(f"  {line}: {result_count} 只")
            else:
                stocks = api.get_block_stocks(line)
                print(f"  {line}: {len(stocks)} 只")

asyncio.run(test())
server.stop()
print("\n完成")