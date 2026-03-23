# 测试更新后的系统板块解析
import sys
import os

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

# 模拟主程序的部分代码
TDX_DIR = r"D:\new_tdx64\T0002"
DATA_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data"
LOG_FILE = os.path.join(DATA_DIR, "test_system_block.log")

# 简单的日志函数
def log(msg):
    print(f"[{msg}]")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{msg}\n")
            f.flush()
    except:
        pass

# 板块名称到文件名的映射
BLOCK_FILE_MAP = {
    '放量回调': 'FLHD',  # 自定义板块
    '前高异动': 'QGYD',  # 自定义板块
    '储能': 'GN880730',  # 系统概念板块
    '风电': 'GN880582',  # 系统概念板块
    '虚拟电厂': 'GN880630',  # 系统概念板块
    '绿色电力': 'GN880753',  # 系统概念板块
    '电力': 'GN880753',  # 默认使用绿色电力（概念板块）
    '光伏': 'GN880544',  # 系统概念板块
}

# 系统板块目录（自动查找）
def find_system_block_dir():
    """自动查找系统板块目录（兼容概念 + 行业 + 地域）"""
    common_dirs = [
        os.path.join(TDX_DIR, "hq_cache"),  # 最常见
        os.path.join(TDX_DIR, "block"),      # 次常见
        os.path.join(TDX_DIR, "hq_block"),   # 部分版本的行业板块目录
        os.path.join(TDX_DIR, "blocknew"),   # 极少数版本会把系统板块放这里
    ]
    
    for dir_path in common_dirs:
        if os.path.exists(dir_path):
            # 检查是否有 infoharbor_block.dat 或其他板块文件
            if os.path.exists(os.path.join(dir_path, "infoharbor_block.dat")):
                log(f"[DEBUG] Found system block dir: {dir_path}")
                return dir_path
    
    # 如果没有找到 infoharbor_block.dat，返回第一个存在的目录
    for dir_path in common_dirs:
        if os.path.exists(dir_path):
            log(f"[DEBUG] Using fallback system block dir: {dir_path}")
            return dir_path
    
    return None

SYSTEM_BLOCK_DIR = find_system_block_dir()

# 系统板块缓存（避免重复解析）
_system_blocks_cache = {}

def get_system_block_stocks_from_infoharbor(block_code):
    """从 infoharbor_block.dat 获取系统板块成分股 - 支持 GN/HY/DQ 前缀"""
    global _system_blocks_cache
    
    # 去掉 GN/HY/DQ 前缀，只保留数字代码
    if block_code.startswith('GN') or block_code.startswith('HY') or block_code.startswith('DQ'):
        numeric_code = block_code[2:]  # 去掉前缀，如 GN880753 -> 880753
    else:
        numeric_code = block_code
    
    # 检查缓存（使用数字代码）
    if numeric_code in _system_blocks_cache:
        log(f"[DEBUG] Using cached block: {numeric_code}")
        return _system_blocks_cache[numeric_code]
    
    if not SYSTEM_BLOCK_DIR:
        log(f"[DEBUG] System block dir not found")
        return []
    
    infoharbor_file = os.path.join(SYSTEM_BLOCK_DIR, "infoharbor_block.dat")
    if not os.path.exists(infoharbor_file):
        log(f"[DEBUG] infoharbor file not exists: {infoharbor_file}")
        return []
    
    stocks = []
    current_block_code = None
    current_block_stocks = []
    
    try:
        with open(infoharbor_file, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()
        
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是板块标题行（支持 GN/HY/DQ 前缀）
            if line.startswith('#GN_') or line.startswith('#HY_') or line.startswith('#DQ_'):
                # 保存上一个板块
                if current_block_code:
                    _system_blocks_cache[current_block_code] = current_block_stocks
                
                # 解析新板块
                parts = line.split(',')
                if len(parts) >= 3:
                    # 去掉前缀获取板块名称
                    prefix = line.split('_')[0]  # #GN, #HY, #DQ
                    block_name = parts[0].replace(prefix + '_', '')
                    code = parts[2]
                    current_block_code = code
                    current_block_stocks = []
                    log(f"[DEBUG] Found system block: {block_name} ({code})")
            
            elif current_block_code and line.startswith('0#'):
                # 解析股票代码
                stock_code = line[2:]
                if stock_code and len(stock_code) >= 6:
                    code = stock_code[:6]
                    market = "SH" if code.startswith("6") else "SZ"
                    full_code = f"{code}.{market}"
                    current_block_stocks.append(full_code)
        
        # 保存最后一个板块
        if current_block_code:
            _system_blocks_cache[current_block_code] = current_block_stocks
        
        # 返回请求的板块（使用数字代码查找）
        if numeric_code in _system_blocks_cache:
            stocks = _system_blocks_cache[numeric_code]
            log(f"[DEBUG] Parsed system block {block_code} ({numeric_code}): {len(stocks)} stocks")
        else:
            log(f"[DEBUG] Block code {block_code} ({numeric_code}) not found in infoharbor_block.dat")
        
    except Exception as e:
        log(f"[ERROR] Failed to parse infoharbor_block.dat: {e}")
        import traceback
        log(f"[ERROR] Traceback: {traceback.format_exc()}")
    
    return stocks

def get_block_stocks_from_file(block_name):
    """从本地文件读取板块成分股 - 支持中文名称映射和系统板块（GN/HY/DQ）"""
    stocks = []
    block_dir = os.path.join(TDX_DIR, "blocknew")
    
    if not os.path.exists(block_dir):
        log(f"[DEBUG] Block dir not exists: {block_dir}")
        return stocks
    
    # 先尝试直接用中文名称作为文件名
    blk_path = os.path.join(block_dir, f"{block_name}.blk")
    log(f"[DEBUG] Trying to read block: {block_name}, path: {blk_path}, exists: {os.path.exists(blk_path)}")
    
    # 如果不存在，尝试使用映射
    if not os.path.exists(blk_path) and block_name in BLOCK_FILE_MAP:
        file_code = BLOCK_FILE_MAP[block_name]
        log(f"[DEBUG] Using mapped code: {file_code} for {block_name}")
        
        # 检查是否是系统板块（以 GN/HY/DQ 开头）
        if file_code.startswith('GN') or file_code.startswith('HY') or file_code.startswith('DQ'):
            # 系统板块从 infoharbor_block.dat 解析
            log(f"[DEBUG] System block ({file_code}), parsing from infoharbor_block.dat")
            return get_system_block_stocks_from_infoharbor(file_code)
        else:
            # 自定义板块在 blocknew 目录
            blk_path = os.path.join(block_dir, f"{file_code}.blk")
            log(f"[DEBUG] Custom block: {file_code}, path: {blk_path}, exists: {os.path.exists(blk_path)}")
    
    if not os.path.exists(blk_path):
        log(f"[DEBUG] Block file not found: {blk_path}")
        return stocks
    
    # 尝试多种编码读取
    encodings_to_try = ['gbk', 'utf-8', 'utf-8-sig', 'ansi', 'latin-1']
    content = None
    
    for encoding in encodings_to_try:
        try:
            with open(blk_path, 'r', encoding=encoding, errors='ignore') as f:
                content = f.read()
            if content and content.strip():
                log(f"[DEBUG] Read file with encoding: {encoding}, length: {len(content)}")
                break
        except Exception as e:
            log(f"[DEBUG] Encoding {encoding} failed: {e}")
            continue
    
    if not content:
        log(f"[DEBUG] Failed to read file content")
        return stocks
    
    # 解析股票代码 - 处理各种换行符
    codes = []
    if '\n' in content:
        codes = [line.strip() for line in content.replace('\r\n', '\n').replace('\r', '\n').split('\n') if line.strip()]
    elif ',' in content:
        codes = [c.strip() for c in content.split(',') if c.strip()]
    else:
        codes = [content.strip()]
    
    log(f"[DEBUG] Parsed {len(codes)} codes from file")
    
    for code in codes:
        if not code or len(code) < 6:
            continue
        # 提取 6 位股票代码
        stock_code = code[:6]
        # 判断市场
        market = "SH" if stock_code.startswith("6") else "SZ"
        full_code = f"{stock_code}.{market}"
        if full_code not in stocks:
            stocks.append(full_code)
    
    log(f"[DEBUG] Final stocks: {len(stocks)}")
    return stocks

# 测试
print("=" * 80)
print("测试系统板块解析（更新版）")
print("=" * 80)

test_blocks = [
    '储能',
    '风电',
    '绿色电力',
    '光伏',
]

for block_name in test_blocks:
    print(f"\n测试板块：{block_name}")
    print("-" * 80)
    stocks = get_block_stocks_from_file(block_name)
    if stocks:
        print(f"  ✓ {block_name}: {len(stocks)} 只股票")
        print(f"    前 5 只：{stocks[:5]}")
    else:
        print(f"  ✗ {block_name}: 0 只股票")

print("\n" + "=" * 80)
print("测试完成")
print("=" * 80)
