import sys
sys.path.insert(0, 'D:/new_tdx64/PYPlugins/user')
from tdx_unified_server_with_consumer import init_consumer_only

api = init_consumer_only('tdx_l2_shared_mem')

stocks = ['300364.SZ', '002361.SZ', '000001.SZ']
for s in stocks:
    q = api.get_stock_quote(s)
    if q:
        print(f"{s}: vol={q.get('volume')}, name={q.get('name')}, price={q.get('last_price')}")
    else:
        print(f"{s}: None")