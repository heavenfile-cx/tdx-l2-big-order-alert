# 测试自定义板块加载
import sys
import os

# 添加路径
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tqcenter import tq

print("=" * 60)
print("测试自定义板块加载")
print("=" * 60)

# 初始化 TQ
tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
tq.initialize(tdx_plugin_path)
print(f"TQ 初始化成功\n")

# 测试本地板块文件
TDX_DIR = r"D:\new_tdx64\T0002"
block_dir = os.path.join(TDX_DIR, "blocknew")

print("1. 检查本地板块文件:")
block_files = {
    '放量回调': 'FLHD.blk',
    '前高异动': 'QGYD.blk',
    '储能': 'CN.blk',
    '风电': 'FD.blk',
    '虚拟电厂': 'XNDC.blk',
    '绿色电力': 'LSDL.blk',
    '电力': 'DL.blk',
}

for name, filename in block_files.items():
    filepath = os.path.join(block_dir, filename)
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()
        codes = [line.strip() for line in content.split('\n') if line.strip()]
        print(f"  ✓ {name} ({filename}): {len(codes)} 只股票")
        if codes:
            print(f"    前 3 只：{codes[:3]}")
    else:
        print(f"  ✗ {name} ({filename}): 文件不存在")

# 测试 TQ 获取板块
print("\n2. 测试 TQ 获取板块成分:")
for name in block_files.keys():
    try:
        stocks_11 = tq.get_stock_list_in_sector(name, block_type=11)
        stocks_12 = tq.get_stock_list_in_sector(name, block_type=12)
        
        count_11 = len(stocks_11) if stocks_11 else 0
        count_12 = len(stocks_12) if stocks_12 else 0
        
        if count_11 > 0:
            print(f"  ✓ {name}: block_type=11 有 {count_11} 只")
        elif count_12 > 0:
            print(f"  ✓ {name}: block_type=12 有 {count_12} 只")
        else:
            print(f"  ✗ {name}: TQ 返回空 (server return none)")
    except Exception as e:
        print(f"  ✗ {name}: 错误 - {e}")

# 测试配置文件解析
print("\n3. 检查配置文件:")
config_file = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"
if os.path.exists(config_file):
    with open(config_file, 'r', encoding='utf-8') as f:
        content = f.read()
    print(f"  配置文件内容:")
    for i, line in enumerate(content.split('\n'), 1):
        if line.strip() and not line.strip().startswith('#'):
            print(f"    {i}: {line.strip()}")
else:
    print(f"  ✗ 配置文件不存在")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
