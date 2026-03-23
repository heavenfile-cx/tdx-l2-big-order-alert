# Test TQ get_stock_list_in_sector functionality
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
print("Testing TQ get_stock_list_in_sector")
print("=" * 60)

# 初始化 TQ
tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
print(f"\n1. Initializing TQ with path: {tdx_plugin_path}")
try:
    result = tq.initialize(tdx_plugin_path)
    print(f"   Initialize result: {result}")
    print(f"   _initialized: {tq._initialized}")
except Exception as e:
    print(f"   Initialize failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试不同的板块名称
test_sectors = [
    "储能",
    "电力",
    "风电",
    "虚拟电厂",
    "绿色电力",
    "创新药",
    "农业化工",
    "化肥概念",
    "CC",  # 持仓
]

print(f"\n2. Testing get_stock_list_in_sector with different block_type:")
for sector in test_sectors:
    print(f"\n   Testing sector: {sector}")
    
    # 测试 block_type=11
    try:
        result_11 = tq.get_stock_list_in_sector(sector, block_type=11)
        print(f"      block_type=11: {len(result_11) if result_11 else 'None'} stocks")
        if result_11 is None:
            print(f"         WARNING: Server returned None!")
        if result_11 and len(result_11) > 0:
            print(f"         Sample: {result_11[:3]}")
    except Exception as e:
        print(f"      block_type=11 ERROR: {e}")
    
    # 测试 block_type=12
    try:
        result_12 = tq.get_stock_list_in_sector(sector, block_type=12)
        print(f"      block_type=12: {len(result_12) if result_12 else 'None'} stocks")
        if result_12 is None:
            print(f"         WARNING: Server returned None!")
        if result_12 and len(result_12) > 0:
            print(f"         Sample: {result_12[:3]}")
    except Exception as e:
        print(f"      block_type=12 ERROR: {e}")
    
    # 总结
    if (result_11 is None) and (result_12 is None):
        print(f"      ❌ BOTH returned None - Server issue or sector not found")
    elif (not result_11 or len(result_11) == 0) and (not result_12 or len(result_12) == 0):
        print(f"      ⚠️  BOTH returned empty lists - Sector may not exist")
    else:
        print(f"      ✓ OK - Got stocks from TQ")

# 测试板块名称映射
print(f"\n3. Testing BLOCK_NAME_MAP:")
BLOCK_NAME_MAP = {
    '短线备选池': 'DXBXC',
    '前高异动': 'QGYD',
    '放量回调': 'FLHD',
    '历史天量': 'LSTL',
    '天量预警': 'TLYJ',
    '储能': 'CN',
    '电力': 'DL',
    '风电': 'FD',
    '虚拟电厂': 'XNDC',
    '绿色电力': 'LSDL',
    '创新药': 'CXY',
    '农业化工': 'NYHG',
    '化肥概念': 'HFGN',
}

for original, mapped in BLOCK_NAME_MAP.items():
    print(f"\n   {original} -> {mapped}")
    try:
        result = tq.get_stock_list_in_sector(mapped, block_type=11)
        if result:
            print(f"      ✓ Mapped name works: {len(result)} stocks")
        else:
            print(f"      ⚠️  Mapped name returned empty")
            # 尝试原名
            result_orig = tq.get_stock_list_in_sector(original, block_type=11)
            if result_orig:
                print(f"      ✓ Original name works: {len(result_orig)} stocks")
    except Exception as e:
        print(f"      ERROR: {e}")

print("\n" + "=" * 60)
print("Test completed")
print("=" * 60)
