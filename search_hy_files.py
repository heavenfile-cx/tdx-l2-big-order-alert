# 搜索通达信安装目录下所有包含 HY 的文件
import os
import glob

TDX_ROOT = r"D:\new_tdx64"

print("搜索通达信目录下所有 HY 相关文件:")
print("=" * 80)

# 递归搜索所有目录
for root, dirs, files in os.walk(TDX_ROOT):
    # 跳过一些明显不相关的目录
    if 'history' in root.lower() or 'backup' in root.lower():
        continue
    
    # 查找包含 hy 的文件
    hy_files = glob.glob(os.path.join(root, "*hy*.dat"))
    hy_files += glob.glob(os.path.join(root, "*HY*.DAT"))
    hy_files += glob.glob(os.path.join(root, "*hy*.blk"))
    hy_files += glob.glob(os.path.join(root, "*HY*.BLK"))
    
    if hy_files:
        print(f"\n目录：{root}")
        for f in hy_files:
            print(f"  {os.path.basename(f)}")
    
    # 也查找 block 相关的文件
    block_files = glob.glob(os.path.join(root, "block*.dat"))
    block_files += glob.glob(os.path.join(root, "BLOCK*.DAT"))
    
    if block_files:
        print(f"\n目录：{root} (block 文件)")
        for f in block_files:
            print(f"  {os.path.basename(f)}")
