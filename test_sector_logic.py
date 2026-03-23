# 测试板块解析 - 不依赖 TQ
import sys
import os
import re

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

# 手动导入需要的函数，避免触发主程序
TDX_DIR = r"D:\new_tdx64\T0002"

def get_block_stocks_from_file(block_name):
    """从本地文件读取板块成分股"""
    stocks = []
    block_dir = os.path.join(TDX_DIR, "blocknew")
    
    if not os.path.exists(block_dir):
        return stocks
    
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    if not os.path.exists(blk_path):
        return stocks
    
    # 尝试多种编码读取
    encodings_to_try = ['gbk', 'utf-8', 'utf-8-sig', 'ansi']
    content = None
    
    for encoding in encodings_to_try:
        try:
            with open(blk_path, 'r', encoding=encoding, errors='ignore') as f:
                content = f.read()
            if content and content.strip():
                break
        except:
            continue
    
    if not content:
        return stocks
    
    # 解析股票代码
    codes = []
    if '\n' in content:
        codes = [line.strip() for line in content.split('\n') if line.strip()]
    elif ',' in content:
        codes = [c.strip() for c in content.split(',') if c.strip()]
    else:
        codes = [content.strip()]
    
    for code in codes:
        if not code or len(code) < 6:
            continue
        stock_code = code[:6]
        market = "SH" if stock_code.startswith("6") else "SZ"
        full_code = f"{stock_code}.{market}"
        if full_code not in stocks:
            stocks.append(full_code)
    
    return stocks

print("=" * 60)
print("测试板块解析（不依赖 TQ）")
print("=" * 60)

# 测试 1: 直接读取本地文件
print("\n1. 测试直接读取本地文件:")
blocks = ['放量回调', '前高异动', '储能', '风电', '虚拟电厂', '绿色电力', '电力']

for block in blocks:
    stocks = get_block_stocks_from_file(block)
    print(f"  {block}: {len(stocks)} 只股票")
    if stocks:
        print(f"    前 3 只：{stocks[:3]}")

# 测试 2: 测试 or 表达式
print("\n2. 测试 or 表达式解析:")

def parse_or_expression(expr):
    """解析 or 表达式"""
    if ' or ' not in expr.lower():
        return get_block_stocks_from_file(expr)
    
    or_parts = re.split(r'\s+or\s+', expr, flags=re.IGNORECASE)
    print(f"  表达式：{expr}")
    print(f"  分解为：{or_parts}")
    
    all_stocks = set()
    for part in or_parts:
        part = part.strip()
        stocks = get_block_stocks_from_file(part)
        print(f"    '{part}': {len(stocks)} 只")
        all_stocks.update(stocks)
    
    return list(all_stocks)

or_exprs = [
    "放量回调 or 前高异动",
    "储能 or 风电 or 虚拟电厂 or 绿色电力 or 电力"
]

for expr in or_exprs:
    result = parse_or_expression(expr)
    print(f"  结果：{len(result)} 只股票\n")

# 测试 3: 测试 and 表达式
print("3. 测试 and 表达式解析:")

def parse_and_expression(expr):
    """解析 and 表达式"""
    if ' and ' not in expr.lower():
        return parse_or_expression(expr)
    
    and_parts = re.split(r'\s+and\s+', expr, flags=re.IGNORECASE)
    print(f"  表达式：{expr}")
    print(f"  分解为：{and_parts}")
    
    result = None
    for part in and_parts:
        part = part.strip()
        stocks = set(parse_or_expression(part))
        print(f"    '{part}': {len(stocks)} 只")
        if result is None:
            result = stocks
        else:
            result &= stocks
    
    return list(result) if result else []

and_expr = "(放量回调 or 前高异动) and (储能 or 风电 or 虚拟电厂 or 绿色电力 or 电力)"
print(f"\n完整表达式：{and_expr}")
result = parse_and_expression(and_expr)
print(f"\n最终结果：{len(result)} 只股票")
if result:
    print(f"前 10 只：{result[:10]}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
