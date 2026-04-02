import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import SharedMemoryBuffer

buf = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)

print("=== 1. 验证CRC32确定性 ===")
results = []
for i in range(5):
    h = buf._get_buffer_index_offset('002361.SZ')
    results.append(h)
print(f"002361.SZ 5次offset: {results}")
print(f"全部相同: {len(set(results)) == 1}")

print("\n=== 2. 验证CRC32无碰撞 ===")
test_codes = ['300364.SZ', '002361.SZ', '002821.SZ', '000001.SZ', '600000.SH']
offsets = []
for code in test_codes:
    off = buf._get_buffer_index_offset(code)
    offsets.append(off)
    print(f"{code} -> offset={off}")

has_collision = len(set(offsets)) != len(offsets)
print(f"有碰撞: {has_collision}")

print("\n=== 3. 验证旧hash有碰撞 ===")
def old_hash(code):
    return sum(ord(c) * (i + 1) for i, c in enumerate(code)) % 512

old_offsets = []
for code in test_codes:
    off = old_hash(code)
    old_offsets.append(off)
    print(f"{code} -> old_offset={off}")

old_has_collision = len(set(old_offsets)) != len(old_offsets)
print(f"旧hash有碰撞: {old_has_collision}")

print("\n=== 总结 ===")
if not has_collision and len(set(results)) == 1:
    print("✓ CRC32: 确定性✓ 无碰撞✓")
else:
    print("✗ CRC32有问题")

if old_has_collision:
    print("✓ 确认旧hash确实有碰撞问题")

buf.close()