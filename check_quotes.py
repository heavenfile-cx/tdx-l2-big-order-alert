import sys
sys.path.insert(0, 'c:/Users/Administrator/Documents/trae_projects/L2 DLL')
from tdx_unified_server_with_consumer import init_consumer_only

api = init_consumer_only('tdx_l2_shared_mem')

stocks = ['300364.SZ', '002361.SZ', '000001.SZ']
print("检查共享内存数据:")
for s in stocks:
    q = api.get_stock_quote(s)
    if q:
        print(f"  {s}: vol={q.get('volume')}, price={q.get('last_price')}")
    else:
        print(f"  {s}: None")