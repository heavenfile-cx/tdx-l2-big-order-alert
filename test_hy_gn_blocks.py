# 测试行业板块和概念板块的区别
import os
import sys

sys.path.insert(0, r"D:\new_tdx64\PYPlugins")
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

# 板块映射配置（更新版）
BLOCK_FILE_MAP = {
    # 自定义板块
    '放量回调': 'FLHD',
    '前高异动': 'QGYD',
    
    # 概念板块 (GN 开头，880xxx)
    '储能': 'GN880730',
    '风电': 'GN880582',
    '虚拟电厂': 'GN880630',
    '绿色电力': 'GN880753',
    '光伏': 'GN880544',
    
    # 行业板块 (HY 开头，881xxx) - 需要通过 TQ API 获取
    '电力 (行业)': 'HY881459',  # 行业板块 - 电力
    '电力设备 (行业)': 'HY881458',  # 行业板块 - 电力设备
}

print("板块映射配置说明:")
print("=" * 80)
print("1. 自定义板块：使用英文代码，如 FLHD、QGYD")
print("2. 概念板块：使用 GN 前缀 + 880xxx 代码，如 GN880730 (储能)")
print("3. 行业板块：使用 HY 前缀 + 881xxx 代码，如 HY881459 (电力行业)")
print("=" * 80)
print("\n配置示例:")
print("BLOCK_FILE_MAP = {")
for name, code in BLOCK_FILE_MAP.items():
    print(f"    '{name}': '{code}',")
print("}")

print("\n使用说明:")
print("-" * 80)
print("概念板块可以直接从本地文件读取（infoharbor_block.dat）")
print("行业板块需要通过 TQ API 获取，或者手动下载行业板块文件")
print("-" * 80)

# 尝试初始化 TQ 并测试行业板块
try:
    from tqcenter import tq
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
    result = tq.initialize(tdx_plugin_path)
    print(f"\nTQ 初始化结果：{result}")
    
    # 测试获取行业板块
    print("\n测试获取行业板块成分股:")
    try:
        stocks = tq.get_stock_list_in_sector("电力", block_type=11)  # 11=行业板块
        if stocks:
            print(f"电力 (行业): {len(stocks)} 只股票")
            print(f"前 5 只：{stocks[:5]}")
        else:
            print("电力 (行业): 0 只股票")
    except Exception as e:
        print(f"获取行业板块失败：{e}")
    
    # 测试获取概念板块
    try:
        stocks = tq.get_stock_list_in_sector("绿色电力", block_type=12)  # 12=概念板块
        if stocks:
            print(f"绿色电力 (概念): {len(stocks)} 只股票")
            print(f"前 5 只：{stocks[:5]}")
        else:
            print("绿色电力 (概念): 0 只股票")
    except Exception as e:
        print(f"获取概念板块失败：{e}")
        
except Exception as e:
    print(f"\nTQ 初始化失败：{e}")
    print("行业板块需要通过 TQ API 获取，当前无法测试")
