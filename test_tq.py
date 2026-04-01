import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')

import tqcenter

print(f'tqcenter.tq id: {id(tqcenter.tq) if hasattr(tqcenter, "tq") else None}')
print(f'tqcenter.tq._initialized: {tqcenter.tq._initialized if hasattr(tqcenter, "tq") and hasattr(tqcenter.tq, "_initialized") else None}')

if hasattr(tqcenter, 'tq') and hasattr(tqcenter.tq, 'get_stock_list_in_sector'):
    tq = tqcenter.tq
    for block in ['储能', '绿色电力', '前高异动', '放量回调']:
        try:
            result = tq.get_stock_list_in_sector(block, block_type=11)
            print(f'{block} (type=11): {len(result) if result else 0} 只')
        except Exception as e:
            print(f'{block} (type=11): 错误 - {e}')