import os

block_dir = r"D:\new_tdx64\T0002\blocknew"

print("策略自选.blk 内容:")
zxg_file = os.path.join(block_dir, "策略自选.blk")
with open(zxg_file, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()
for line in lines[:10]:
    print(f"  原始: {repr(line.strip())}")

print("\nCC.blk 内容:")
cc_file = os.path.join(block_dir, "CC.blk")
with open(cc_file, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()
for line in lines:
    print(f"  原始: {repr(line.strip())}")