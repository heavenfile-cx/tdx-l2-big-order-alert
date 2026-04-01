import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')

from ddyj_monitor_l2_full import get_sector_stocks

blocks = ['持仓', '策略自选', '前高异动', '放量回调', '绿色电力', '储能', '风电', '光伏', '虚拟电厂', '半导体']
for b in blocks:
    stocks = get_sector_stocks(b)
    print(f'{b}: {len(stocks)} 只')