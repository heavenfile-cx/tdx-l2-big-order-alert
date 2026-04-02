import sys
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
from tdx_unified_server_with_consumer import BlockLoader
from ddyj_single_file import BlockNameMapper
import zlib

loader = BlockLoader(r'D:\new_tdx64\T0002')
loader.load()
mapper = BlockNameMapper()
mapper.set_api_provider(loader.get_block_stocks)
mapper._loaded = True

lines = open(r'c:/Users/Administrator/Documents/trae_projects/L2 DLL/data/ddyj_config.txt', encoding='utf-8').readlines()
monitored = set()
for l in lines:
    l = l.strip()
    if not l or l.startswith('#'):
        continue
    result = mapper.resolve_block_expression(l)
    monitored.update(result)

print(f"监控股票数: {len(monitored)}")

hashes = {}
collisions = []
for code in monitored:
    h400 = zlib.crc32(code.encode()) % 400
    h512 = zlib.crc32(code.encode()) % 512
    if h400 in hashes:
        collisions.append((code, hashes[h400], h400, h512))
    else:
        hashes[h400] = code

print(f"\n碰撞检测 (mod 400):")
if collisions:
    for c1, c2, h400, h512 in collisions:
        print(f"  {c1} <-> {c2} (hash={h400})")
else:
    print("  无碰撞")

print(f"\n碰撞检测 (mod 512):")
hashes512 = {}
collisions512 = []
for code in monitored:
    h512 = zlib.crc32(code.encode()) % 512
    if h512 in hashes512:
        collisions512.append((code, hashes512[h512], h512))
    else:
        hashes512[h512] = code

if collisions512:
    for c1, c2, h512 in collisions512:
        print(f"  {c1} <-> {c2} (hash={h512})")
else:
    print("  无碰撞")