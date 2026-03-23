# 测试正确的文件读取方式
import sys
import os

TDX_DIR = r"D:\new_tdx64\T0002"

def get_block_stocks_from_file_fixed(block_name):
    """从本地文件读取板块成分股 - 修复版本"""
    stocks = []
    block_dir = os.path.join(TDX_DIR, "blocknew")
    
    if not os.path.exists(block_dir):
        print(f"  目录不存在：{block_dir}")
        return stocks
    
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    if not os.path.exists(blk_path):
        print(f"  文件不存在：{blk_path}")
        return stocks
    
    print(f"  读取文件：{blk_path}")
    
    # 尝试多种编码读取
    encodings_to_try = ['gbk', 'utf-8', 'utf-8-sig', 'ansi', 'latin-1']
    content = None
    used_encoding = None
    
    for encoding in encodings_to_try:
        try:
            with open(blk_path, 'r', encoding=encoding, errors='ignore') as f:
                content = f.read()
            if content and content.strip():
                used_encoding = encoding
                break
        except Exception as e:
            print(f"    编码 {encoding} 失败：{e}")
            continue
    
    if not content:
        print(f"  无法读取文件内容")
        return stocks
    
    print(f"  使用编码：{used_encoding}")
    print(f"  内容长度：{len(content)}")
    print(f"  前 100 字符：{repr(content[:100])}")
    
    # 解析股票代码 - 处理 CRLF 换行符
    lines = content.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    print(f"  行数：{len(lines)}")
    
    codes = []
    for line in lines:
        line = line.strip()
        if line and len(line) >= 6:
            codes.append(line)
    
    print(f"  有效代码数：{len(codes)}")
    print(f"  前 5 个代码：{codes[:5]}")
    
    # 转换为标准格式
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
print("测试正确的文件读取方式")
print("=" * 60)

# 测试各个板块
blocks = ['放量回调', '前高异动', '储能', '风电', '虚拟电厂', '绿色电力', '电力']

for block in blocks:
    print(f"\n{block}:")
    stocks = get_block_stocks_from_file_fixed(block)
    print(f"  结果：{len(stocks)} 只股票")
    if stocks:
        print(f"  前 5 只：{stocks[:5]}")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
