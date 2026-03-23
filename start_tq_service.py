# TQ Data Service 启动脚本
# 一键启动 TQ 数据服务

import sys
import os
import time
from datetime import datetime

print("=" * 60)
print("TQ Data Service 启动脚本")
print("=" * 60)
print()

# 检查 Redis
print("1️⃣ 检查 Redis 包...")
try:
    import redis
    print("✅ Redis 包已安装")
except ImportError:
    print(f"❌ Redis 包未安装")
    print("请运行：pip install redis")
    input("按回车键退出...")
    sys.exit(1)

print()
print("2️⃣ 检查 Redis 服务...")
try:
    r = redis.Redis(host='localhost', port=6379, db=0)
    r.ping()
    print("✅ Redis 服务正常")
except Exception as e:
    print(f"❌ Redis 服务异常：{e}")
    print("请先启动 Redis 服务！")
    input("按回车键退出...")
    sys.exit(1)

print()

# 检查通达信目录
print("3️⃣ 检查通达信目录...")
tdx_dir = r"D:\new_tdx64"
if os.path.exists(tdx_dir):
    print(f"✅ 通达信目录存在：{tdx_dir}")
else:
    print(f"❌ 通达信目录不存在：{tdx_dir}")
    input("按回车键退出...")
    sys.exit(1)

# 检查 PYPlugins 目录
pyplugins_dir = os.path.join(tdx_dir, "PYPlugins")
if os.path.exists(pyplugins_dir):
    print(f"✅ PYPlugins 目录存在：{pyplugins_dir}")
else:
    print(f"❌ PYPlugins 目录不存在：{pyplugins_dir}")
    input("按回车键退出...")
    sys.exit(1)

# 检查 user 子目录
user_dir = os.path.join(pyplugins_dir, "user")
if os.path.exists(user_dir):
    print(f"✅ user 目录存在：{user_dir}")
else:
    print(f"❌ user 目录不存在：{user_dir}")
    input("按回车键退出...")
    sys.exit(1)

print()

# 检查 TQ 模块
print("4️⃣ 检查 TQ 模块...")
tq_path = os.path.join(pyplugins_dir, "tqcenter.py")
if os.path.exists(tq_path):
    print(f"✅ TQ 模块存在：{tq_path}")
else:
    print(f"❌ TQ 模块不存在：{tq_path}")
    input("按回车键退出...")
    sys.exit(1)

print()

# 检查服务程序
print("5️⃣ 检查服务程序...")
service_script = os.path.join(user_dir, "tq_data_service.py")
if os.path.exists(service_script):
    print(f"✅ 服务程序存在：{service_script}")
else:
    print(f"❌ 服务程序不存在：{service_script}")
    input("按回车键退出...")
    sys.exit(1)

print()

# 判断交易时间
print("6️⃣ 判断交易时间...")
now = datetime.now()
current_time = now.hour * 100 + now.minute
is_trading = False

if now.weekday() < 5:  # 周一到周五
    if 915 <= current_time <= 1130 or 1300 <= current_time <= 1500:
        is_trading = True
        print(f"✅ 当前是交易时间")
    else:
        print(f"⏰ 当前是非交易时间（交易时间：9:15-11:30, 13:00-15:00）")
        print(f"   程序将等待到交易时间才初始化 TQ")
else:
    print(f"⏰ 今天是周末，非交易时间")
    print(f"   程序将等待到交易时间才初始化 TQ")

print()

# 启动服务
print("7️⃣ 启动 TQ Data Service...")
print("=" * 60)
print()

# 执行服务程序
sys.path.insert(0, pyplugins_dir)
sys.path.insert(0, user_dir)

try:
    from tq_data_service import main
    main()
except KeyboardInterrupt:
    print("\n程序已停止")
except Exception as e:
    print(f"\n❌ 程序异常：{e}")
    import traceback
    traceback.print_exc()
    input("按回车键退出...")
