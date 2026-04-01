import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

from tdx_unified_server_with_consumer import BlockLoader
import os

TDX_DIR = r'D:\new_tdx64\T0002'
block_dir = os.path.join(TDX_DIR, "blocknew")

alias_to_block = {
    "持仓": "CC",
    "前高异动": "QGYD",
    "放量回调": "FLHD",
    "天量预警": "TLYJ",
}

loader = BlockLoader(TDX_DIR)
loader.load()

def get_block_stocks(block_name):
    stocks = set()

    mapped_name = alias_to_block.get(block_name, block_name)

    blk_files = {}
    short_names = {}
    for fname in os.listdir(block_dir):
        if fname.endswith('.blk'):
            full_name = fname[:-4]
            blk_files[full_name] = os.path.join(block_dir, fname)
            if full_name.startswith("ZBSJXXXXXX"):
                short_name = full_name[10:].rstrip('_1').rstrip('_0')
                short_names[short_name] = full_name
            elif full_name.endswith('_1'):
                short_names[full_name[:-2]] = full_name
            elif full_name.endswith('_0'):
                short_names[full_name[:-2]] = full_name

    blk_path = None
    if mapped_name in blk_files:
        blk_path = blk_files[mapped_name]
    elif block_name in short_names:
        blk_path = blk_files.get(short_names[block_name])
    elif block_name == "zxg" and "ZXG" in blk_files:
        blk_path = blk_files["ZXG"]
    elif block_name in ("自选股", "策略自选") and "策略自选" in blk_files:
        blk_path = blk_files["策略自选"]
    elif block_name in ("CC", "持仓") and "ZCCG" in blk_files:
        blk_path = blk_files["ZCCG"]

    if blk_path and os.path.exists(blk_path):
        try:
            with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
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
                    stocks.add(full_code)
        except:
            pass

    if not stocks:
        loader_stocks = loader.get_block_stocks(mapped_name)
        if loader_stocks:
            stocks.update(loader_stocks)

    return stocks

print("=== 各板块获取测试 ===")
blocks = ['持仓', '策略自选', '前高异动', '放量回调', '绿色电力', '储能', '风电', '光伏', '虚拟电厂', '半导体']
for b in blocks:
    s = get_block_stocks(b)
    print(f'{b}: {len(s)} 只')

print("\n=== 配置文件解析测试 ===")
lines = open(r'c:/Users/Administrator/Documents/trae_projects/L2 DLL/data/ddyj_config.txt', encoding='utf-8').readlines()
total = set()
for line in lines:
    line = line.strip()
    if not line or line.startswith('#'):
        continue

    parts = line.split('且')
    block_stocks = None
    for part in parts:
        part = part.strip()
        if not part:
            continue
        s = get_block_stocks(part)
        if block_stocks is None:
            block_stocks = s
        else:
            block_stocks = block_stocks.intersection(s)

    if block_stocks:
        total.update(block_stocks)
        print(f"配置行 '{line}': {len(block_stocks)} 只")

print(f"\n总监控股票: {len(total)} 只")