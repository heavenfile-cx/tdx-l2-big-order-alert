# DDYJ Monitor L2 - 系统板块解析器
# 功能：从 infoharbor_block.dat 解析通达信系统板块

import os
import re

TDX_DIR = r"D:\new_tdx64\T0002"
SYSTEM_BLOCK_DIR = os.path.join(TDX_DIR, "hq_cache")
INFOHARBOR_BLOCK_FILE = os.path.join(SYSTEM_BLOCK_DIR, "infoharbor_block.dat")

# 板块名称到代码的映射
BLOCK_NAME_TO_CODE = {
    '储能': 'GN880730',
    '风电': 'GN880582',
    '虚拟电厂': 'GN880630',
    '绿色电力': 'GN880753',
    '电力': 'GN880753',  # 使用绿色电力
    '光伏': 'GN880544',
    '新能源车': 'GN880951',
}

def parse_infoharbor_block():
    """解析 infoharbor_block.dat 文件，返回所有板块"""
    if not os.path.exists(INFOHARBOR_BLOCK_FILE):
        print(f"文件不存在：{INFOHARBOR_BLOCK_FILE}")
        return {}
    
    blocks = {}
    current_block_code = None
    current_block_stocks = []
    
    with open(INFOHARBOR_BLOCK_FILE, 'r', encoding='gbk', errors='ignore') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 检查是否是板块标题行
        if line.startswith('#GN_'):
            # 保存上一个板块
            if current_block_code:
                blocks[current_block_code] = current_block_stocks
            
            # 解析新板块
            # 格式：#GN_板块名称，股票数量，板块代码，...
            parts = line.split(',')
            if len(parts) >= 3:
                block_name = parts[0].replace('#GN_', '')
                block_code = parts[2]
                current_block_code = block_code
                current_block_stocks = []
                print(f"找到板块：{block_name} ({block_code})")
        
        elif current_block_code and line.startswith('0#'):
            # 解析股票代码（去掉 '0#' 前缀）
            stock_code = line[2:]
            if stock_code and len(stock_code) >= 6:
                # 提取 6 位股票代码
                code = stock_code[:6]
                # 判断市场
                market = "SH" if code.startswith("6") else "SZ"
                full_code = f"{code}.{market}"
                current_block_stocks.append(full_code)
    
    # 保存最后一个板块
    if current_block_code:
        blocks[current_block_code] = current_block_stocks
    
    return blocks

def get_system_block_stocks(block_name):
    """获取系统板块成分股"""
    if block_name not in BLOCK_NAME_TO_CODE:
        print(f"未知的板块：{block_name}")
        return []
    
    block_code = BLOCK_NAME_TO_CODE[block_name]
    blocks = parse_infoharbor_block()
    
    if block_code in blocks:
        stocks = blocks[block_code]
        print(f"板块 {block_name} ({block_code}): {len(stocks)} 只股票")
        return stocks
    else:
        print(f"板块代码不存在：{block_code}")
        return []

if __name__ == "__main__":
    print("=" * 60)
    print("测试系统板块解析")
    print("=" * 60)
    
    # 测试所有板块
    for block_name in BLOCK_NAME_TO_CODE.keys():
        stocks = get_system_block_stocks(block_name)
        if stocks:
            print(f"  {block_name}: {len(stocks)} 只股票")
            print(f"    前 5 只：{stocks[:5]}")
        else:
            print(f"  {block_name}: 0 只股票")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
