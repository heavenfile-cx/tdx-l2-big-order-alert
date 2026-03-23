import sys
sys.path.insert(0, r"D:\new_tdx64\PYPlugins\user")

from tqcenter import tq
import os

os.chdir(r"D:\new_tdx64\PYPlugins\user")

try:
    tq.initialize(__file__)
    print("TQ initialized OK")
except Exception as e:
    print(f"TQ init failed: {e}")

stocks = ["000001.SZ", "600000.SH", "000858.SZ"]
print(f"Testing {len(stocks)} stocks...")

for i, code in enumerate(stocks):
    snapshot = tq.get_market_snapshot(code)
    print(f"[{i+1}] {code}: {snapshot}")
    if i >= 2:
        break
