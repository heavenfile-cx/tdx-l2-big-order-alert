import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

from ddyj_single_file import BlockNameMapper
from tdx_unified_server_with_consumer import init_consumer_only

api = init_consumer_only('tdx_l2_shared_mem')
mapper = BlockNameMapper()
mapper.set_api_provider(api.get_block_stocks)
mapper._loaded = True

lines = open(r'c:/Users/Administrator/Documents/trae_projects/L2 DLL/data/ddyj_config.txt', encoding='utf-8').readlines()
total = set()
for l in lines:
    l = l.strip()
    if not l or l.startswith('#'):
        continue
    result = mapper.resolve_block_expression(l)
    total.update(result)
    print(f"配置行 '{l}': {len(result)} 只")

print(f"\n总监控股票: {len(total)} 只")