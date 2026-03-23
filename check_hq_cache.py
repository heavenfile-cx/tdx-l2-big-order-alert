# 详细检查 hq_cache 目录
import os

hq_cache_dir = r"D:\new_tdx64\T0002\hq_cache"

print("=" * 60)
print(f"检查目录：{hq_cache_dir}")
print("=" * 60)

if not os.path.exists(hq_cache_dir):
    print("目录不存在！")
else:
    print(f"\n目录存在")
    
    # 列出所有文件
    files = os.listdir(hq_cache_dir)
    print(f"文件总数：{len(files)}")
    
    # 按类型分类
    blk_files = [f for f in files if f.endswith('.blk')]
    dat_files = [f for f in files if f.endswith('.dat')]
    cfg_files = [f for f in files if f.endswith('.cfg')]
    other_files = [f for f in files if not (f.endswith('.blk') or f.endswith('.dat') or f.endswith('.cfg'))]
    
    print(f"\n.blk 文件：{len(blk_files)}")
    if blk_files:
        print(f"  示例：{blk_files[:20]}")
    
    print(f"\n.dat 文件：{len(dat_files)}")
    if dat_files:
        print(f"  示例：{dat_files[:20]}")
    
    print(f"\n.cfg 文件：{len(cfg_files)}")
    if cfg_files:
        print(f"  示例：{cfg_files[:20]}")
    
    print(f"\n其他文件：{len(other_files)}")
    if other_files:
        print(f"  示例：{other_files[:20]}")
    
    # 查找特定文件
    print("\n" + "=" * 60)
    print("查找特定文件:")
    
    target_files = ['class.dat', 'block.cfg', 'GN.blk', 'HY.blk', 'DQ.blk']
    for target in target_files:
        if target in files:
            filepath = os.path.join(hq_cache_dir, target)
            print(f"  ✓ {target} - 大小：{os.path.getsize(filepath)} bytes")
        else:
            # 模糊匹配
            similar = [f for f in files if target.split('.')[0] in f]
            if similar:
                print(f"  ~ {target} - 找到相似：{similar[:10]}")
            else:
                print(f"  ✗ {target} - 未找到")
