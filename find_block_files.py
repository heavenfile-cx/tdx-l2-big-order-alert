# 查找所有可能的板块文件
import os
import glob

TDX_DIR = r"D:\new_tdx64\T0002"
HQ_CACHE_DIR = os.path.join(TDX_DIR, "hq_cache")
BLOCK_DIR = os.path.join(TDX_DIR, "block")

print("搜索所有包含板块信息的文件:")
print("=" * 80)

# 搜索相关目录
dirs_to_search = [
    HQ_CACHE_DIR,
    BLOCK_DIR,
    TDX_DIR
]

for search_dir in dirs_to_search:
    if os.path.exists(search_dir):
        print(f"\n目录：{search_dir}")
        print("-" * 80)
        
        # 查找 .dat 文件
        dat_files = glob.glob(os.path.join(search_dir, "*.dat"))
        for f in dat_files:
            fname = os.path.basename(f)
            if 'block' in fname.lower() or 'hy' in fname.lower() or 'gn' in fname.lower():
                print(f"  {fname}")
        
        # 查找 .blk 文件
        blk_files = glob.glob(os.path.join(search_dir, "*.blk"))
        if blk_files:
            print(f"  .blk 文件数量：{len(blk_files)}")
            # 显示前 10 个
            for bf in blk_files[:10]:
                print(f"    {os.path.basename(bf)}")
            if len(blk_files) > 10:
                print(f"    ... 还有 {len(blk_files) - 10} 个")
