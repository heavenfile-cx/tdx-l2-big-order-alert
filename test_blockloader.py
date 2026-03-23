import sys
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")
from tdx_unified_server_with_consumer import BlockLoader
import logging

logging.basicConfig(level=logging.INFO)

loader = BlockLoader()
loader.load()

print('\n测试 CC 板块:')
cc_stocks = loader.get_block_stocks("CC")
print(f'CC 股票数: {len(cc_stocks)}')
print(f'CC 股票: {cc_stocks}')

print('\n测试 GN_创新药 板块:')
chuangxin_stocks = loader.get_block_stocks("GN_创新药")
print(f'创新药 股票数: {len(chuangxin_stocks)}')
print(f'创新药 股票前10: {chuangxin_stocks[:10]}')