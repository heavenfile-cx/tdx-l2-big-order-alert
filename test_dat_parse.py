import os
import struct

block_dir = r"D:\new_tdx64\T0002\blocknew"

print("检查 blocknew 目录中所有 .dat 文件:")
for f in os.listdir(block_dir):
    if f.endswith('.dat'):
        path = os.path.join(block_dir, f)
        size = os.path.getsize(path)
        count = size // 80 if size >= 80 else 0
        print(f"  {f}: {size} bytes, ~{count} 只股票")

print("\n检查 infoharbor_block.dat 中创新药:")
hq_cache = r"D:\new_tdx64\T0002\hq_cache"
infoharbor = os.path.join(hq_cache, "infoharbor_block.dat")
if os.path.exists(infoharbor):
    with open(infoharbor, 'r', encoding='gbk', errors='ignore') as f:
        for line in f:
            if '创新药' in line or 'GN' in line[:20]:
                print(f"  {line.strip()[:100]}")

print("\n检查 hq_cache 目录:")
for f in os.listdir(hq_cache):
    print(f"  {f}")