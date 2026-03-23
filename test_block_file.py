# 直接测试 get_block_stocks_from_file
import sys
import os

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from ddyj_monitor_l2_full import get_block_stocks_from_file, TDX_DIR

print("测试 get_block_stocks_from_file")
print("=" * 60)

# 测试各个板块
blocks = ['放量回调', '前高异动', '储能', '风电', '虚拟电厂', '绿色电力', '电力']

for block in blocks:
    filepath = os.path.join(TDX_DIR, "blocknew", f"{block}.blk")
    exists = os.path.exists(filepath)
    stocks = get_block_stocks_from_file(block)
    
    print(f"\n{block}:")
    print(f"  文件路径：{filepath}")
    print(f"  文件存在：{exists}")
    print(f"  股票数量：{len(stocks)}")
    if stocks:
        print(f"  前 5 只：{stocks[:5]}")
