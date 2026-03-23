import os

block_dir = r"D:\new_tdx64\T0002\blocknew"
if os.path.exists(block_dir):
    print("所有.blk文件 (原始字节):")
    for f in os.listdir(block_dir):
        if f.endswith('.blk'):
            print(f"  原始: {repr(f)}")

    print("\n尝试查找包含'持仓'的文件:")
    for f in os.listdir(block_dir):
        if f.endswith('.blk'):
            if '持' in f or '仓' in f or 'chicang' in f.lower():
                print(f"  找到: {f}")

    print("\n所有.blk文件列表:")
    for f in sorted(os.listdir(block_dir)):
        if f.endswith('.blk'):
            print(f"  {f}")
else:
    print(f"目录不存在: {block_dir}")