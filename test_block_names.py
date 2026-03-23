import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from ddyj_single_file import BlockNameMapper

block_mapper = BlockNameMapper()
block_mapper.load()

print("查找包含'持仓'的板块:")
for name, code in block_mapper.block_name_to_code.items():
    if "持仓" in name:
        print(f"  {name} -> {code}")

print("\n查找包含'创新'的板块:")
for name, code in block_mapper.block_name_to_code.items():
    if "创新" in name:
        print(f"  {name} -> {code}")

print("\n查找包含'无人'的板块:")
for name, code in block_mapper.block_name_to_code.items():
    if "无人" in name:
        print(f"  {name} -> {code}")

print("\n所有板块名称示例 (前20个):")
for i, (name, code) in enumerate(list(block_mapper.block_name_to_code.items())[:20]):
    print(f"  {name} -> {code}")