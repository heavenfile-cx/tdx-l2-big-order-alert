# 解析 infoharbor_block.dat 文件
import os
import struct

hq_cache_dir = r"D:\new_tdx64\T0002\hq_cache"
infoharbor_block_file = os.path.join(hq_cache_dir, "infoharbor_block.dat")

print("=" * 60)
print("解析 infoharbor_block.dat")
print("=" * 60)

if not os.path.exists(infoharbor_block_file):
    print("文件不存在！")
else:
    print(f"文件大小：{os.path.getsize(infoharbor_block_file):,} bytes")
    
    # 读取整个文件
    with open(infoharbor_block_file, 'r', encoding='gbk', errors='ignore') as f:
        content = f.read()
    
    # 按行分割
    lines = content.split('\n')
    print(f"总行数：{len(lines)}")
    
    # 解析板块
    blocks = {}
    current_block_name = None
    current_block_stocks = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 检查是否是板块标题行
        if line.startswith('#GN_'):
            # 保存上一个板块
            if current_block_name:
                blocks[current_block_name] = current_block_stocks
            
            # 解析新板块
            parts = line.split(',')
            block_info = parts[0]  # #GN_通达信
            block_code = parts[2] if len(parts) > 2 else ''
            
            current_block_name = f"GN{block_code}"
            current_block_stocks = []
            print(f"\n找到板块：{current_block_name}")
        
        elif current_block_name and line.startswith('0#'):
            # 解析股票代码
            stock_code = line[2:]  # 去掉 '0#' 前缀
            if stock_code:
                current_block_stocks.append(stock_code)
    
    # 保存最后一个板块
    if current_block_name:
        blocks[current_block_name] = current_block_stocks
    
    print(f"\n共找到 {len(blocks)} 个板块")
    
    # 显示前 10 个板块
    print("\n前 10 个板块:")
    for i, (name, stocks) in enumerate(list(blocks.items())[:10]):
        print(f"  {i+1}. {name}: {len(stocks)} 只股票")
        if stocks:
            print(f"     前 5 只：{stocks[:5]}")
