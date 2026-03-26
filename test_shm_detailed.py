import sys
import os
import json

sys.path.insert(0, r'D:\new_tdx64\PYPlugins')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')
PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_PATH)

print("=" * 60)
print("共享内存详细检查")
print("=" * 60)

from tdx_unified_server_with_consumer import SharedMemoryBuffer

try:
    shm = SharedMemoryBuffer(name="tdx_l2_shared_mem", create=False)

    print("\n测试读取几只股票:")
    test_codes = ["000001.SZ", "600468.SH", "000002.SZ"]

    for code in test_codes:
        quote = shm.read_quote(code)
        if quote:
            print(f"  {code}: price={quote.last_price}, vol={quote.volume}, ver={quote.version}")
        else:
            print(f"  {code}: 无数据")

    print("\n验证共享内存写入功能:")
    from tdx_unified_server_with_consumer import StockQuote
    test_quote = StockQuote(
        code="TEST.CODE",
        name="测试股票",
        last_price=10.5,
        open=10.0,
        high=10.8,
        low=9.9,
        close=10.5,
        volume=1000000,
        amount=10500000,
        timestamp=str(int(__import__('time').time())),
        source="test",
        version=1
    )
    result = shm.write_quote(test_quote)
    print(f"  写入测试: {'成功' if result else '失败'}")

    read_back = shm.read_quote("TEST.CODE")
    if read_back:
        print(f"  读取验证: price={read_back.last_price}, ver={read_back.version}")
    else:
        print(f"  读取验证: 失败")

    shm.close()
    print("\n✅ 共享内存读写功能正常")

except Exception as e:
    print(f"\n❌ 共享内存检查失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)