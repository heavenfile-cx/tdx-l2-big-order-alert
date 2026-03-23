# 测试读取通达信系统板块
import sys
import os
import struct

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

TDX_DIR = r"D:\new_tdx64\T0002"

print("=" * 60)
print("测试读取通达信系统板块")
print("=" * 60)

# 检查可能的系统板块目录
possible_dirs = [
    os.path.join(TDX_DIR, "T0002", "hq_cache"),
    os.path.join(TDX_DIR, "T0002", "block"),
    os.path.join(TDX_DIR, "hq_cache"),
    os.path.join(TDX_DIR, "block"),
]

print("\n1. 检查系统板块目录:")
for dir_path in possible_dirs:
    exists = os.path.exists(dir_path)
    print(f"  {'✓' if exists else '✗'} {dir_path}")
    if exists:
        # 列出目录内容
        try:
            files = os.listdir(dir_path)
            blk_files = [f for f in files if f.endswith('.blk')]
            if blk_files:
                print(f"    找到 {len(blk_files)} 个 .blk 文件")
                print(f"    示例：{blk_files[:5]}")
        except:
            pass

# 检查映射文件
print("\n2. 检查板块映射文件:")
mapping_files = [
    os.path.join(TDX_DIR, "T0002", "hq_cache", "class.dat"),
    os.path.join(TDX_DIR, "T0002", "hq_cache", "block.cfg"),
    os.path.join(TDX_DIR, "hq_cache", "class.dat"),
    os.path.join(TDX_DIR, "hq_cache", "block.cfg"),
]

for map_file in mapping_files:
    exists = os.path.exists(map_file)
    print(f"  {'✓' if exists else '✗'} {map_file}")
    if exists:
        print(f"    文件大小：{os.path.getsize(map_file)} bytes")
        # 尝试读取前几行
        try:
            with open(map_file, 'rb') as f:
                data = f.read(500)
                # 尝试解码
                try:
                    text = data.decode('gbk', errors='ignore')
                    print(f"    内容预览：{repr(text[:200])}")
                except:
                    print(f"    二进制数据：{data[:100].hex()}")
        except Exception as e:
            print(f"    读取失败：{e}")

# 尝试读取系统板块文件
print("\n3. 尝试读取系统板块文件:")

# 先找可能的板块文件
gn_pattern = "GN"  # 概念
hy_pattern = "HY"  # 行业
dq_pattern = "DQ"  # 地域

for dir_path in possible_dirs:
    if not os.path.exists(dir_path):
        continue
    
    files = os.listdir(dir_path)
    
    # 找概念板块
    gn_files = [f for f in files if f.startswith('GN') and f.endswith('.blk')]
    if gn_files:
        print(f"\n  概念板块目录：{dir_path}")
        print(f"    找到 {len(gn_files)} 个概念板块")
        print(f"    示例：{gn_files[:10]}")
    
    # 找行业板块
    hy_files = [f for f in files if f.startswith('HY') and f.endswith('.blk')]
    if hy_files:
        print(f"\n  行业板块目录：{dir_path}")
        print(f"    找到 {len(hy_files)} 个行业板块")
        print(f"    示例：{hy_files[:10]}")
    
    # 找地域板块
    dq_files = [f for f in files if f.startswith('DQ') and f.endswith('.blk')]
    if dq_files:
        print(f"\n  地域板块目录：{dir_path}")
        print(f"    找到 {len(dq_files)} 个地域板块")
        print(f"    示例：{dq_files[:10]}")

# 尝试读取具体的板块文件
print("\n4. 尝试读取具体板块文件:")
test_files = [
    os.path.join(TDX_DIR, "T0002", "hq_cache", "GN001.blk"),
    os.path.join(TDX_DIR, "T0002", "hq_cache", "HY001.blk"),
    os.path.join(TDX_DIR, "T0002", "block", "GN001.blk"),
]

for test_file in test_files:
    if os.path.exists(test_file):
        print(f"\n  读取：{test_file}")
        print(f"    文件大小：{os.path.getsize(test_file)} bytes")
        try:
            with open(test_file, 'rb') as f:
                data = f.read(100)
                print(f"    前 100 字节：{data.hex()}")
        except Exception as e:
            print(f"    读取失败：{e}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
