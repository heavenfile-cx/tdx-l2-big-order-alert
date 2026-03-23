# 查找板块名称到代码的映射
import os

hq_cache_dir = r"D:\new_tdx64\T0002\hq_cache"

print("=" * 60)
print("查找板块名称到代码的映射")
print("=" * 60)

# 查找可能包含映射信息的文件
mapping_files = [
    os.path.join(hq_cache_dir, "infoharbor_ex.code"),
    os.path.join(hq_cache_dir, "infoharbor_ex.name"),
]

for mapping_file in mapping_files:
    if os.path.exists(mapping_file):
        print(f"\n检查文件：{os.path.basename(mapping_file)}")
        print(f"文件大小：{os.path.getsize(mapping_file):,} bytes")
        
        # 读取前 1000 行
        with open(mapping_file, 'r', encoding='gbk', errors='ignore') as f:
            lines = []
            for i, line in enumerate(f):
                if i >= 1000:  # 只读前 1000 行
                    break
                lines.append(line.strip())
        
        # 查找可能的板块信息
        print(f"总共 {len(lines)} 行")
        
        # 查找包含特定关键词的行
        keywords = ['储能', '风电', '电力', '虚拟电厂', '绿色电力', '光伏', '新能源']
        print(f"\n查找关键词：{keywords}")
        
        for keyword in keywords:
            print(f"\n  关键词：{keyword}")
            found_lines = []
            for line in lines:
                if keyword in line:
                    found_lines.append(line)
                    if len(found_lines) >= 5:  # 只显示前 5 个匹配
                        break
            
            if found_lines:
                for found_line in found_lines:
                    print(f"    {found_line[:200]}")
            else:
                print(f"    未找到")
    else:
        print(f"文件不存在：{mapping_file}")

# 现在检查 infoharbor_block.dat 文件，看是否有板块名称信息
print("\n" + "=" * 60)
print("检查 infoharbor_block.dat 中的板块名称")

infoharbor_block_file = os.path.join(hq_cache_dir, "infoharbor_block.dat")
with open(infoharbor_block_file, 'r', encoding='gbk', errors='ignore') as f:
    content = f.read()

# 查找可能的板块名称
lines = content.split('\n')
print(f"总共 {len(lines)} 行")

# 查找包含关键词的板块标题
keywords = ['储能', '风电', '电力', '虚拟电厂', '绿色电力', '光伏', '新能源']
print(f"\n在板块标题中查找关键词：{keywords}")

for keyword in keywords:
    print(f"\n  关键词：{keyword}")
    found_blocks = []
    for line in lines:
        if line.startswith('#') and keyword in line:
            found_blocks.append(line)
            if len(found_blocks) >= 5:
                break
    
    if found_blocks:
        for block in found_blocks:
            print(f"    {block[:200]}")
    else:
        print(f"    未找到")

print("\n" + "=" * 60)
print("查找完成")
print("=" * 60)
