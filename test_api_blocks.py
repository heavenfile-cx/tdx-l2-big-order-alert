import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import TDXUnifiedServer, get_consumer_api
from ddyj_single_file import BlockNameMapper
import time

server = TDXUnifiedServer()
server.start()
time.sleep(1)

api = get_consumer_api()

block_mapper = BlockNameMapper()
block_mapper.set_api_provider(api.get_block_stocks)
block_mapper.load()

print("测试配置的板块表达式:")
print("\n1. 持仓 且 创新药:")
result1 = block_mapper.resolve_block_expression('持仓 且 创新药')
print(f"   结果: {result1}")

print("\n2. 持仓 且 无人机:")
result2 = block_mapper.resolve_block_expression('持仓 且 无人机')
print(f"   结果: {result2}")

print("\n3. 持仓 且 创新药 且 无人机 (三重条件):")
result3 = block_mapper.resolve_block_expression('持仓 且 创新药 且 无人机')
print(f"   结果: {result3}")

server.stop()