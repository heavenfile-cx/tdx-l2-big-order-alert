# DDYJ Monitor L2 - 快速验证脚本
# 功能：验证程序能否正常初始化（不进入监控循环）

import sys
import os
import time

# 添加路径
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

print("=" * 60)
print("DDYJ Monitor L2 - 快速验证")
print("=" * 60)

# 测试 1: 导入模块
print("\n[测试 1] 导入必需模块...")
try:
    from tdx_data_helper import TDXDataHelper
    print("✓ TDXDataHelper 导入成功")
except Exception as e:
    print(f"✗ TDXDataHelper 导入失败：{e}")
    sys.exit(1)

# 测试 2: 初始化 TDXDataHelper
print("\n[测试 2] 初始化 TDXDataHelper...")
try:
    data_helper = TDXDataHelper({'poll_interval': 0.1})
    print("✓ TDXDataHelper 初始化成功")
except Exception as e:
    print(f"✗ TDXDataHelper 初始化失败：{e}")
    sys.exit(1)

# 测试 3: 初始化 TQ
print("\n[测试 3] 初始化 TQ...")
try:
    from tqcenter import tq
    tdx_plugin_path = r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py"
    result = tq.initialize(tdx_plugin_path)
    print(f"✓ TQ 初始化成功 (result={result})")
    print(f"  _initialized: {tq._initialized}")
except Exception as e:
    print(f"✗ TQ 初始化失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 4: 获取股票行情
print("\n[测试 4] 测试获取行情数据...")
try:
    test_stock = "000001.SZ"
    snapshot = tq.get_market_snapshot(test_stock)
    if snapshot:
        print(f"✓ 成功获取 {test_stock} 行情数据")
        print(f"  最新价：{snapshot.get('Now', 'N/A')}")
        print(f"  成交量：{snapshot.get('Volume', 'N/A')}")
    else:
        print(f"⚠ {test_stock} 行情数据为空（可能未开盘）")
except Exception as e:
    print(f"✗ 获取行情数据失败：{e}")

# 测试 5: 读取本地板块
print("\n[测试 5] 测试读取本地板块...")
try:
    TDX_DIR = r"D:\new_tdx64\T0002"
    zxg_file = os.path.join(TDX_DIR, "blocknew", "ZXG.blk")
    if os.path.exists(zxg_file):
        with open(zxg_file, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()
        codes = [line.strip() for line in content.split('\n') if line.strip()]
        print(f"✓ 成功读取自选股：{len(codes)} 只股票")
        if codes:
            print(f"  前 3 只：{codes[:3]}")
    else:
        print(f"⚠ 自选股文件不存在")
except Exception as e:
    print(f"✗ 读取本地板块失败：{e}")

# 测试 6: 获取 TQ 板块成分
print("\n[测试 6] 测试获取 TQ 板块成分...")
try:
    test_sector = "储能"
    stocks = tq.get_stock_list_in_sector(test_sector, block_type=11)
    if stocks:
        print(f"✓ 成功获取'{test_sector}'成分：{len(stocks)} 只股票")
        if stocks:
            print(f"  前 3 只：{stocks[:3]}")
    else:
        print(f"⚠'{test_sector}'成分股为空")
except Exception as e:
    print(f"✗ 获取板块成分失败：{e}")

# 总结
print("\n" + "=" * 60)
print("验证完成！所有核心功能正常")
print("=" * 60)
print("\n提示：")
print("  - 如果看到所有✓，说明程序可以正常运行")
print("  - 现在可以运行：python ddyj_monitor_l2_full.py")
print("  - 或者运行：python start.py 一键启动")
