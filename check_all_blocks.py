# 查找所有 HY_和 GN_开头的板块
import os

TDX_DIR = r"D:\new_tdx64\T0002"
SYSTEM_BLOCK_DIR = os.path.join(TDX_DIR, "hq_cache")
INFOHARBOR_BLOCK_FILE = os.path.join(SYSTEM_BLOCK_DIR, "infoharbor_block.dat")

if not os.path.exists(INFOHARBOR_BLOCK_FILE):
    print(f"文件不存在：{INFOHARBOR_BLOCK_FILE}")
else:
    print("查找所有包含'电力'的行:")
    print("=" * 80)
    
    with open(INFOHARBOR_BLOCK_FILE, 'r', encoding='gbk', errors='ignore') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    hy_count = 0
    gn_count = 0
    
    for line in lines:
        if '电力' in line and (line.startswith('#HY_') or line.startswith('#GN_')):
            print(line[:200])  # 只打印前 200 个字符
            if line.startswith('#HY_'):
                hy_count += 1
            elif line.startswith('#GN_'):
                gn_count += 1
    
    print("=" * 80)
    print(f"行业板块 (HY_): {hy_count} 个")
    print(f"概念板块 (GN_): {gn_count} 个")
    
    # 显示前 10 个行业板块
    print("\n前 10 个行业板块:")
    count = 0
    for line in lines:
        if line.startswith('#HY_') and count < 10:
            print(line[:150])
            count += 1
