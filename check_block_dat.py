# 检查板块相关的 dat 文件
import os
import struct

hq_cache_dir = r"D:\new_tdx64\T0002\hq_cache"

print("=" * 60)
print("检查板块相关的 .dat 文件")
print("=" * 60)

block_dat_files = [
    'csiblock.dat',    # 可能是行业板块
    'hkblock.dat',     # 可能是港股板块
    'jjblock.dat',     # 可能是基金板块
    'mgblock.dat',     # 可能是美股板块
    'sbblock.dat',     # 可能是市场板块
    'sgxblock.dat',    # 可能是新加坡板块
    'spblock.dat',     # 可能是特别板块
    'ukblock.dat',     # 可能是英国板块
    'infoharbor_block.dat',
]

for dat_file in block_dat_files:
    filepath = os.path.join(hq_cache_dir, dat_file)
    if os.path.exists(filepath):
        size = os.path.getsize(filepath)
        print(f"\n{dat_file}:")
        print(f"  文件大小：{size:,} bytes")
        
        # 读取文件头
        try:
            with open(filepath, 'rb') as f:
                header = f.read(200)
                # 尝试解码为文本
                try:
                    text = header.decode('gbk', errors='ignore')
                    # 过滤掉不可打印字符
                    text = ''.join(c for c in text if c.isprintable() or c in '\n\r\t')
                    print(f"  文件头：{text[:150]}")
                except:
                    print(f"  文件头（十六进制）：{header[:50].hex()}")
        except Exception as e:
            print(f"  读取失败：{e}")

# 检查 infoharbor_block.dat 和 infoharbor_ex.code
print("\n" + "=" * 60)
print("检查 infoharbor 相关文件:")

info_files = [
    'infoharbor_block.dat',
    'infoharbor_ex.code',
    'infoharbor_ex.name',
]

for info_file in info_files:
    filepath = os.path.join(hq_cache_dir, info_file)
    if os.path.exists(filepath):
        size = os.path.getsize(filepath)
        print(f"\n{info_file}:")
        print(f"  文件大小：{size:,} bytes")
        
        try:
            with open(filepath, 'rb') as f:
                # 读取前 500 字节
                data = f.read(500)
                try:
                    text = data.decode('gbk', errors='ignore')
                    text = ''.join(c for c in text if c.isprintable() or c in '\n\r\t')
                    print(f"  内容预览：{text[:300]}")
                except:
                    print(f"  内容（十六进制）：{data[:100].hex()}")
        except Exception as e:
            print(f"  读取失败：{e}")

print("\n" + "=" * 60)
print("检查完成")
print("=" * 60)
