import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from ddyj_single_file import BlockNameMapper

block_mapper = BlockNameMapper()
block_mapper.load()

print("block_name_to_code 中的自定义板块:")
for name, code in block_mapper.block_name_to_code.items():
    if not code.startswith('GN'):
        print(f"  {name} -> {code}")

print("\n自定义板块的股票数量:")
for name in block_mapper.block_name_to_code.keys():
    if not name.startswith('GN'):
        if name in block_mapper.stock_to_blocks:
            print(f"  {name}: {len(block_mapper.stock_to_blocks[name])} 只")
        else:
            print(f"  {name}: 0 只 (未加载)")

print("\n检查'策略自选'和'持仓':")
print(f"  '策略自选' in block_name_to_code: {'策略自选' in block_mapper.block_name_to_code}")
print(f"  '持仓' in block_name_to_code: {'持仓' in block_mapper.block_name_to_code}")
print(f"  '策略自选' in stock_to_blocks: {'策略自选' in block_mapper.stock_to_blocks}")
print(f"  '持仓' in stock_to_blocks: {'持仓' in block_mapper.stock_to_blocks}")