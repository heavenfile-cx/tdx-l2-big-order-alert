import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import init_consumer_only

print("=== 验证共享内存读写一致性 ===")
api = init_consumer_only('tdx_l2_shared_mem')
test_codes = ['300364.SZ', '002361.SZ', '002821.SZ', '000001.SZ', '600000.SH']

all_ok = True
for code in test_codes:
    q = api.get_stock_quote(code)
    if q:
        read_code = q.get('code')
        match = "OK" if read_code == code else "MISMATCH"
        if read_code != code:
            all_ok = False
        print(f"{code}: read={read_code}, price={q.get('last_price')} {match}")
    else:
        print(f"{code}: None (数据未写入)")

print()
if all_ok:
    print("PASS: 所有股票读取一致，无hash碰撞问题")
else:
    print("FAIL: 存在读取不一致问题")