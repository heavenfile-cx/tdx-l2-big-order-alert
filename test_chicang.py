import os

block_dir = r"D:\new_tdx64\T0002\blocknew"
if os.path.exists(block_dir):
    print("所有.blk文件:")
    all_files = os.listdir(block_dir)
    for f in sorted(all_files):
        if f.endswith('.blk'):
            print(f"  {f}")
else:
    print(f"目录不存在: {block_dir}")

print("\n查找包含'持仓'的文件:")
for f in all_files:
    if '持仓' in f:
        print(f"  找到: {f}")

print("\n检查策略自选文件内容:")
zxg_file = os.path.join(block_dir, "策略自选.blk")
if os.path.exists(zxg_file):
    with open(zxg_file, 'r', encoding='gbk', errors='ignore') as file:
        lines = file.readlines()
        print(f"  总行数: {len(lines)}")
        print(f"  前5行:")
        for line in lines[:5]:
            print(f"    {line.strip()}")