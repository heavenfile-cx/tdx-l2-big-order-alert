import sys
sys.path.insert(0, '.')
from pytdx.hq import TdxHq_API

print("列出 pytdx 所有可用方法...")
api = TdxHq_API(auto_retry=True, raise_exception=False)
print("\nTdxHq_API 方法列表:")
for m in dir(api):
    if not m.startswith('_'):
        print(f"  {m}")