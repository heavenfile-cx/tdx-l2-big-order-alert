import os

block_dir = r"D:\new_tdx64\T0002\blocknew"
if os.path.exists(block_dir):
    print("自定义板块文件:")
    for f in os.listdir(block_dir):
        if f.endswith('.blk'):
            filepath = os.path.join(block_dir, f)
            with open(filepath, 'r', encoding='gbk', errors='ignore') as file:
                lines = file.readlines()
                stocks = [l.strip() for l in lines if l.strip() and not l.startswith('#')]
            print(f"  {f[:-4]} ({len(stocks)} 只股票)")
else:
    print(f"目录不存在: {block_dir}")