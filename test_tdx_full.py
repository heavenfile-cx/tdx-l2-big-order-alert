import sys
sys.path.insert(0, '.')
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
import asyncio

server = TDXUnifiedServer()
server.start()

async def check():
    await asyncio.sleep(3)

    # 直接检查TQ fetcher
    if server.tq_fetcher and server.tq_fetcher.connected:
        print("TQ已连接，检查获取600468...")
        try:
            stocks = server.tq_fetcher.get_all_stocks()
            print(f"全市场股票数: {len(stocks)}")
            for s in stocks[:20]:
                print(f"  {s}")
            if '600468.SH' in stocks:
                print("600468.SH 在全市场列表中!")
            else:
                print("600468.SH 不在全市场列表中!")
        except Exception as e:
            print(f"获取全市场股票失败: {e}")
    else:
        print("TQ未连接")

asyncio.run(check())
print("按Enter退出")
input()
