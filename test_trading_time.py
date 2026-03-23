# 测试交易时间判断
import sys
sys.path.insert(0, r"c:\Users\Administrator\Documents\trae_projects\L2 DLL")

from ddyj_monitor_l2_full import is_trading_time
from datetime import datetime

print("=" * 60)
print("交易时间判断测试")
print("=" * 60)

now = datetime.now()
print(f"\n当前时间：{now.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"星期：{now.strftime('%A')}")
print(f"weekday(): {now.weekday()} (0=周一，6=周日)")

trading = is_trading_time()
print(f"\n是否交易时间：{trading}")

print("\n" + "=" * 60)
print("交易时间规则：")
print("  - 周一到周五 (weekday 0-4)")
print("  - 上午：9:15-11:30")
print("  - 下午：13:00-15:00")
print("  - 周末和节假日：非交易时间")
print("=" * 60)

if trading:
    print("\n✅ 当前是交易时间，程序将初始化 TQ 获取实时数据")
else:
    print("\n⏰ 当前是非交易时间，程序使用本地数据模式")
    print("   不会尝试初始化 TQ，避免无意义重试")

input("\n按回车退出...")
