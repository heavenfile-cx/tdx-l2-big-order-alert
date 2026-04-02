import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import init_consumer_only, BlockLoader
from ddyj_single_file import BlockNameMapper

print("=== 读取配置文件，检查所有60只股票 ===")
loader = BlockLoader(r'D:\new_tdx64\T0002')
loader.load()
mapper = BlockNameMapper()
mapper.set_api_provider(loader.get_block_stocks)
mapper._loaded = True

lines = open(r'c:/Users/Administrator/Documents/trae_projects/L2 DLL/data/ddyj_config.txt', encoding='utf-8').readlines()
monitored = set()
for l in lines:
    l = l.strip()
    if not l or l.startswith('#'):
        continue
    result = mapper.resolve_block_expression(l)
    monitored.update(result)

print(f"监控股票数: {len(monitored)}")

api = init_consumer_only('tdx_l2_shared_mem')

errors = []
for code in sorted(monitored):
    q = api.get_stock_quote(code)
    if q:
        read_code = q.get('code')
        if read_code != code:
            errors.append(f"{code} 读取到 {read_code}")
    else:
        errors.append(f"{code} 无数据")

print()
if errors:
    print("FAIL:")
    for e in errors:
        print(f"  - {e}")
else:
    print("PASS: 所有60只股票读取一致")