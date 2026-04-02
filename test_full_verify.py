import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import init_consumer_only

print("=== 全面验证共享内存：检查所有读取的code是否匹配 ===")
api = init_consumer_only('tdx_l2_shared_mem')

q1 = api.get_stock_quote('300364.SZ')
q2 = api.get_stock_quote('002361.SZ')
q3 = api.get_stock_quote('002821.SZ')
q4 = api.get_stock_quote('300364.SZ')
q5 = api.get_stock_quote('002361.SZ')

errors = []
if q1 and q1.get('code') != '300364.SZ':
    errors.append(f"300364.SZ 读取到 {q1.get('code')}")
if q2 and q2.get('code') != '002361.SZ':
    errors.append(f"002361.SZ 读取到 {q2.get('code')}")
if q3 and q3.get('code') != '002821.SZ':
    errors.append(f"002821.SZ 读取到 {q3.get('code')}")
if q4 and q4.get('code') != '300364.SZ':
    errors.append(f"300364.SZ 再次读取到 {q4.get('code')}")
if q5 and q5.get('code') != '002361.SZ':
    errors.append(f"002361.SZ 再次读取到 {q5.get('code')}")

print(f"300364.SZ: read={q1.get('code') if q1 else None}, price={q1.get('last_price') if q1 else None}")
print(f"002361.SZ: read={q2.get('code') if q2 else None}, price={q2.get('last_price') if q2 else None}")
print(f"002821.SZ: read={q3.get('code') if q3 else None}, price={q3.get('last_price') if q3 else None}")
print(f"300364.SZ(again): read={q4.get('code') if q4 else None}, price={q4.get('last_price') if q4 else None}")
print(f"002361.SZ(again): read={q5.get('code') if q5 else None}, price={q5.get('last_price') if q5 else None}")

print()
if errors:
    print("FAIL:")
    for e in errors:
        print(f"  - {e}")
else:
    print("PASS")