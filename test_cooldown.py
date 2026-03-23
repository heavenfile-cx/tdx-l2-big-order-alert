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
    await asyncio.sleep(1)

    from ddyj_single_file import DDYJSystem

    system = DDYJSystem()
    if not await system.initialize():
        print('系统初始化失败!')
        return

    print(f'初始化成功, 监控股票数: {len(system.subscribe_stocks)}')

    await system.start()
    print('等待10秒接收数据...')

    await asyncio.sleep(10)

    stats = system.get_stats()
    print(f'\n=== 测试结果 ===')
    print(f'data_received: {stats.get("data_received", 0)}')
    print(f'data_processed: {stats.get("data_processed", 0)}')
    print(f'alerts_generated: {system.alert_engine.alerts_generated}')
    print(f'cooldown_tracker: {system.alert_engine.cooldown_tracker}')

    await system.shutdown()

asyncio.run(test())
server.stop()
print('完成')