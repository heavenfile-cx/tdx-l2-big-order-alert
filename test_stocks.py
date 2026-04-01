import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')

from tdx_unified_server_with_consumer import BlockLoader

loader = BlockLoader(r'D:\new_tdx64\T0002')
loader.load()

for name in ['FG_最近异动', 'QGYD', 'GN_绿色电力', '绿色电力']:
    stocks = loader.get_block_stocks(name)
    print(f'{name}: {len(stocks)} 只')