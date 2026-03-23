import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from ddyj_single_file import BlockNameMapper

block_mapper = BlockNameMapper()
block_mapper.load()

print("load() 之后:")
print(f"  block_name_to_code 数量: {len(block_mapper.block_name_to_code)}")
print(f"  stock_to_blocks 数量: {len(block_mapper.stock_to_blocks)}")
print(f"  'CC' in stock_to_blocks: {'CC' in block_mapper.stock_to_blocks}")
print(f"  '策略自选' in stock_to_blocks: {'策略自选' in block_mapper.stock_to_blocks}")

if 'CC' in block_mapper.stock_to_blocks:
    print(f"  CC 股票数: {len(block_mapper.stock_to_blocks['CC'])}")
    print(f"  CC 股票前5: {block_mapper.stock_to_blocks['CC'][:5]}")

if '策略自选' in block_mapper.stock_to_blocks:
    print(f"  策略自选 股票数: {len(block_mapper.stock_to_blocks['策略自选'])}")

print("\n检查别名映射:")
print(f"  alias_to_block: {block_mapper.alias_to_block}")