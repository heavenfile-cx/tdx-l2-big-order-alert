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

for mod in [400, 512, 4096]:
    hashes = {}
    collisions = []
    for code in monitored:
        h = zlib.crc32(code.encode()) % mod
        if h in hashes:
            collisions.append((code, hashes[h], h))
        else:
            hashes[h] = code
    print(f"mod {mod}: {len(collisions)} 碰撞")