import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

from tqcenter import tq

print(f"TQ module: {tq}")
print(f"Has _initialized: {hasattr(tq, '_initialized')}")
if hasattr(tq, '_initialized'):
    print(f"_initialized value: {tq._initialized}")
