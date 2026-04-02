#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""非交易时段验证脚本 - 不依赖 TQ"""

import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from tdx_unified_server_with_consumer import SharedMemoryBuffer

def main():
    shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)

    print("=" * 60)
    print("非交易时段验证")
    print("=" * 60)

    # 1. 扫描所有股票数据
    print("\n[1] 扫描共享内存中的股票数据")
    found = []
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
                        found.append((code, name, d))
        except:
            pass

    print(f"  找到 {len(found)} 只股票")

    # 2. 检查股票名称
    print("\n[2] 检查股票名称")
    name_ok = 0
    name_empty = 0
    name_default = 0
    for code, name, d in found:
        if not name:
            name_empty += 1
        elif name.startswith("股票"):
            name_default += 1
        else:
            name_ok += 1

    print(f"  正常名称: {name_ok} 只")
    print(f"  空名称: {name_empty} 只")
    print(f"  默认名称(股票xxxxx): {name_default} 只")

    # 3. 验证 hash 碰撞检测
    print("\n[3] 验证 read_quote 是否正确")
    collision_detected = 0
    read_ok = 0
    read_none = 0
    for code, name, d in found[:10]:  # 只检查前10只
        quote = shm.read_quote(code)
        if quote is None:
            read_none += 1
            print(f"  {code}: read_quote 返回 None (可能 hash 碰撞)")
        elif quote.code != code:
            collision_detected += 1
            print(f"  {code}: 数据错乱! 读取到 {quote.code}")
        else:
            read_ok += 1

    print(f"  读取正常: {read_ok}")
    print(f"  返回 None: {read_none}")
    print(f"  数据错乱: {collision_detected}")

    # 4. 正常关闭
    print("\n[4] 测试关闭")
    try:
        shm.close()
        print("  close() 成功")
    except Exception as e:
        print(f"  close() 失败: {e}")

    print("\n" + "=" * 60)
    print("验证完成")
    print("=" * 60)

if __name__ == "__main__":
    main()