import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import SharedMemoryBuffer
import zlib

buf = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)

print("=== 检查偏移量 ===")
test_codes = ['300364.SZ', '002361.SZ', '002821.SZ', '000001.SZ', '600000.SH']
for code in test_codes:
    idx_off = buf._get_buffer_index_offset(code)
    buf_idx = buf._get_active_buffer(code)
    print(f"{code}: index_offset={idx_off}, buffer_idx={buf_idx}")

print()
print("=== CRC32值 ===")
for code in test_codes:
    h = zlib.crc32(code.encode())
    print(f"{code}: crc32={h}, mod512={h % 512}")

buf.close()