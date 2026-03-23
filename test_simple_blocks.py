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

print("1. 自定义板块股票:")
print(f"   策略自选: {block_mapper.stock_to_blocks.get('策略自选', [])[:5]}...")
print(f"   CC: {block_mapper.stock_to_blocks.get('CC', [])}")

print("\n2. 读取配置的板块:")
with open("config/monitored_blocks.txt", "r", encoding="utf-8") as f:
    for line in f:
        expr = line.strip()
        if expr and not expr.startswith("#"):
            print(f"   '{expr}'")

print("\n3. 测试解析单个板块:")
print(f"   '策略自选' -> {block_mapper.resolve_block_expression('策略自选')}")
print(f"   'CC' -> {block_mapper.resolve_block_expression('CC')}")
print(f"   '持仓' -> {block_mapper.resolve_block_expression('持仓')}")
print(f"   '创新药' -> {block_mapper.resolve_block_expression('创新药')[:5]}...")

print("\n4. 测试 AND 逻辑:")
result = block_mapper.resolve_block_expression('持仓 且 创新药')
print(f"   '持仓 且 创新药' -> {result}")
result2 = block_mapper.resolve_block_expression('CC')
print(f"   'CC' -> {result2}")

server.stop()