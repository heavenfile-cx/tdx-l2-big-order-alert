# 测试板块解析逻辑
import sys
import os

# 添加路径
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

# 导入函数
from ddyj_monitor_l2_full import get_block_stocks_from_file, get_sector_stocks, parse_sector_expression, log, TDX_DIR

print("=" * 60)
print("测试板块解析逻辑")
print("=" * 60)

# 测试 1: 直接读取本地文件
print("\n1. 测试直接读取本地文件:")
blocks_to_test = ['放量回调', '前高异动', '储能', '风电', '虚拟电厂', '绿色电力', '电力']

for block in blocks_to_test:
    stocks = get_block_stocks_from_file(block)
    print(f"  {block}: {len(stocks)} 只股票")
    if stocks:
        print(f"    前 3 只：{stocks[:3]}")

# 测试 2: 测试单个板块
print("\n2. 测试 get_sector_stocks (单个板块):")
for block in blocks_to_test:
    stocks = get_sector_stocks(block, tq_available=False)
    print(f"  {block}: {len(stocks)} 只股票")

# 测试 3: 测试 or 表达式
print("\n3. 测试 or 表达式:")
expr = "放量回调 or 前高异动"
print(f"  表达式：{expr}")
result = get_sector_stocks(expr, tq_available=False)
print(f"  结果：{len(result)} 只股票")

expr2 = "储能 or 风电 or 虚拟电厂 or 绿色电力 or 电力"
print(f"  表达式：{expr2}")
result2 = get_sector_stocks(expr2, tq_available=False)
print(f"  结果：{len(result2)} 只股票")

# 测试 4: 测试 and 表达式
print("\n4. 测试 and 表达式:")
expr3 = "(放量回调 or 前高异动) and (储能 or 风电)"
print(f"  表达式：{expr3}")
result3 = get_sector_stocks(expr3, tq_available=False)
print(f"  结果：{len(result3)} 只股票")
if result3:
    print(f"  前 5 只：{result3[:5]}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
