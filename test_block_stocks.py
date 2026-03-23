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
block_mapper.load()

print("读取板块配置: config/monitored_blocks.txt")
expressions = []
with open("config/monitored_blocks.txt", "r", encoding="utf-8") as f:
    for line in f:
        expr = line.strip()
        if expr and not expr.startswith("#"):
            expressions.append(expr)
            print(f"  解析板块: {expr}")

print("\n加载自定义板块股票...")
for code in server.monitor_stocks:
    quote = api.get_stock_quote(code)
    if quote:
        blocks = quote.get("blocks", [])
        for b in blocks:
            if b not in block_mapper.stock_to_blocks:
                block_mapper.stock_to_blocks[b] = []
            block_mapper.stock_to_blocks[b].append(code)

print(f"  系统板块映射: {len(block_mapper.stock_to_blocks)} 个板块")

print("\n根据配置的板块筛选股票...")
all_stocks = set()
for expr in expressions:
    stocks = block_mapper.resolve_block_expression(expr)
    print(f"  '{expr}' -> {len(stocks)} 只: {stocks}")
    all_stocks.update(stocks)

print(f"\n最终监控股票: {len(all_stocks)} 只")
print(f"股票列表: {all_stocks}")

server.stop()