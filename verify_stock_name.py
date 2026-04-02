#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描共享内存中的所有股票"""

import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import SharedMemoryBuffer

def main():
    shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)

    print("=" * 60)
    print("共享内存中的股票扫描")
    print("=" * 60)

    found = []
    # 扫描所有可能的槽位
    for i in range(400):
        try:
            shm.shm.seek(shm.HEADER_SIZE + i * shm.entry_size)
            len_bytes = shm.shm.read(4)
            if len(len_bytes) >= 4:
                data_len = int.from_bytes(len_bytes, 'little')
                if 0 < data_len < shm.BUFFER_DATA_SIZE:
                    data_bytes = shm.shm.read(data_len)
                    data_str = data_bytes.decode('utf-8').rstrip('\0')
                    import json
                    d = json.loads(data_str)
                    code = d.get('code', '')
                    name = d.get('name', '')
                    if code:
                        found.append((code, name))
        except:
            pass

    print(f"找到 {len(found)} 只股票:")
    for code, name in found[:20]:
        print(f"  {code}: {name}")
    if len(found) > 20:
        print(f"  ... 还有 {len(found) - 20} 只")

    shm.close()

if __name__ == "__main__":
    main()