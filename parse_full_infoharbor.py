# 完整解析 infoharbor_block.dat
import os

TDX_DIR = r"D:\new_tdx64\T0002"
INFOHARBOR_FILE = os.path.join(TDX_DIR, "hq_cache", "infoharbor_block.dat")

print(f"解析文件：{INFOHARBOR_FILE}")
print("=" * 80)

with open(INFOHARBOR_FILE, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()

# 统计不同类型板块
gn_blocks = []
hy_blocks = []
dq_blocks = []
other_blocks = []

for line in lines:
    line = line.strip()
    if line.startswith('#GN_'):
        gn_blocks.append(line)
    elif line.startswith('#HY_'):
        hy_blocks.append(line)
    elif line.startswith('#DQ_'):
        dq_blocks.append(line)
    elif line.startswith('#'):
        other_blocks.append(line)

print(f"概念板块 (GN_): {len(gn_blocks)} 个")
print(f"行业板块 (HY_): {len(hy_blocks)} 个")
print(f"地域板块 (DQ_): {len(dq_blocks)} 个")
print(f"其他板块：{len(other_blocks)} 个")

# 显示所有包含"电力"的板块
print("\n" + "=" * 80)
print("所有包含'电力'的板块:")
print("=" * 80)

all_blocks = gn_blocks + hy_blocks + dq_blocks + other_blocks
for block in all_blocks:
    if '电力' in block:
        print(block[:200])

# 显示前 5 个行业板块
if hy_blocks:
    print("\n" + "=" * 80)
    print("前 5 个行业板块:")
    print("=" * 80)
    for block in hy_blocks[:5]:
        print(block[:150])
