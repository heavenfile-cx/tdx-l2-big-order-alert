import sys
import os
import time

sys.path.insert(0, r'D:\new_tdx64\PYPlugins')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')
PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

print("=" * 60)
print("服务器组件测试")
print("=" * 60)

print("\n1. 测试TQ初始化...")
from tqcenter import tq

tq._initialized = False
tq.run_id = -1

init_files = [
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_full.py",
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor_l2_launcher.py",
    r"D:\new_tdx64\PYPlugins\user\ddyj_monitor.py",
]
init_path = None
for f in init_files:
    if os.path.exists(f):
        init_path = f
        print(f"   找到初始化文件: {f}")
        break

if not init_path:
    print("   错误: 没有找到有效的初始化文件")
    sys.exit(1)

result = tq.initialize(init_path)
print(f"   初始化结果: {result}, run_id: {tq.run_id}")

if tq.run_id >= 0:
    print("   ✅ TQ初始化成功")
else:
    print("   ⚠️ TQ初始化失败，检查是否有其他程序占用")

print("\n2. 测试共享内存读取...")
from tdx_unified_server_with_consumer import SharedMemoryBuffer

try:
    shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)
    quote = shm.read_quote("000001.SZ")
    if quote:
        print(f"   ✅ 共享内存读取成功: {quote.code} price={quote.last_price}")
    else:
        print("   ⚠️ 共享内存数据为空（可能服务器未运行）")
    shm.close()
except Exception as e:
    print(f"   ⚠️ 共享内存读取失败: {e}")

print("\n3. 测试数据获取...")
try:
    snapshot = tq.get_market_snapshot("000001.SZ")
    if snapshot:
        print(f"   ✅ 快照获取成功: type={type(snapshot).__name__}")
        if isinstance(snapshot, dict):
            price = snapshot.get('now', snapshot.get('last_price', 0))
            vol = snapshot.get('vol', snapshot.get('volume', 0))
            print(f"   数据: price={price}, volume={vol}")
    else:
        print("   ⚠️ 快照为空")
except Exception as e:
    print(f"   ⚠️ 快照获取失败: {e}")

print("\n4. 测试配置加载...")
TDX_DIR = r"D:\new_tdx64\T0002"
zxg_path = os.path.join(TDX_DIR, "blocknew", "ZXG.blk")
if os.path.exists(zxg_path):
    stocks = []
    with open(zxg_path, 'r', encoding='gbk', errors='ignore') as f:
        content = f.read()
    codes = [line.strip() for line in content.split('\n') if line.strip()]
    for code in codes:
        if len(code) >= 6:
            stock_code = code[:6]
            market = "SH" if stock_code.startswith("6") else "SZ"
            stocks.append(f"{stock_code}.{market}")
    print(f"   ✅ 自选股加载成功: {len(stocks)} 只")
else:
    print(f"   ⚠️ 自选股文件不存在")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)