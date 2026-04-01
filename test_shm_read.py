import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import init_consumer_only

api = init_consumer_only('tdx_l2_shared_mem')
test_codes = ['300364.SZ', '002361.SZ', '002821.SZ']
for code in test_codes:
    q = api.get_stock_quote(code)
    if q:
        print(f'{code}: code={q.get("code")}, price={q.get("last_price")}, vol={q.get("volume")}')
    else:
        print(f'{code}: None')