import os

block_dir = r"D:\new_tdx64\T0002\blocknew"

print("CC.blk 原始内容:")
cc_file = os.path.join(block_dir, "CC.blk")
with open(cc_file, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()
for line in lines:
    code = line.strip()
    if code:
        print(f"  '{code}' (len={len(code)})")

print("\n检查哪些是标准6位股票代码:")
for line in lines:
    code = line.strip()
    if code and len(code) == 6 and code.isdigit():
        if code.startswith('6'):
            print(f"  标准股票: {code}.SH")
        elif code.startswith(('0', '3')):
            print(f"  标准股票: {code}.SZ")