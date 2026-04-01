import sys
sys.path.insert(0, 'c:/Users/Administrator/Documents/trae_projects/L2 DLL')
from tdx_unified_server_with_consumer import init_consumer_only

api = init_consumer_only('tdx_l2_shared_mem')

print("检查共享内存数据:")
for code in ['300364.SZ', '002361.SZ', '000001.SZ', '002821.SZ']:
    q = api.get_stock_quote(code)
    if q:
        print(f"  {code}: code={q.get('code')}, vol={q.get('volume')}, price={q.get('last_price')}")
    else:
        print(f"  {code}: None")