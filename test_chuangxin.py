import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from ddyj_single_file import BlockNameMapper

block_mapper = BlockNameMapper()
block_mapper.load()

print("查找'创新药':")
print(f"  block_name_to_code 中: {'创新药' in block_mapper.block_name_to_code}")
if '创新药' in block_mapper.block_name_to_code:
    code = block_mapper.block_name_to_code['创新药']
    print(f"  板块代码: {code}")
    print(f"  stock_to_blocks[{code}]: {block_mapper.stock_to_blocks.get(code, 'NOT FOUND')}")

print("\n包含'创新'的系统板块:")
for name, code in block_mapper.block_name_to_code.items():
    if '创新' in name and code.startswith('GN'):
        print(f"  {name} -> {code}")

print("\n包含'药'的系统板块:")
for name, code in block_mapper.block_name_to_code.items():
    if '药' in name and code.startswith('GN'):
        print(f"  {name} -> {code}")