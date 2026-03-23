# DDYJ Monitor L2 - 快速启动脚本
# 功能：自动检查并启动程序

import subprocess
import sys
import os

print("=" * 60)
print("DDYJ Monitor L2 - 启动程序")
print("=" * 60)

# 1. 先运行检查脚本
print("\n[步骤 1/2] 运行启动前检查...")
check_script = os.path.join(os.path.dirname(__file__), "start_check.py")

if os.path.exists(check_script):
    result = subprocess.run([sys.executable, check_script], cwd=os.path.dirname(__file__))
    
    if result.returncode != 0:
        print("\n" + "=" * 60)
        print("检查未通过，是否继续启动？")
        print("=" * 60)
        response = input("输入 y 继续启动，其他键退出：")
        if response.lower() != 'y':
            sys.exit(0)
else:
    print("检查脚本不存在，跳过检查...")

# 2. 启动主程序
print("\n[步骤 2/2] 启动主程序...")
main_script = os.path.join(os.path.dirname(__file__), "ddyj_monitor_l2_full.py")

if not os.path.exists(main_script):
    print(f"错误：主程序文件不存在：{main_script}")
    sys.exit(1)

print("=" * 60)
print("启动成功！按 Ctrl+C 停止程序")
print("=" * 60)
print()

# 运行主程序
try:
    subprocess.run([sys.executable, main_script], cwd=os.path.dirname(__file__))
except KeyboardInterrupt:
    print("\n\n程序已停止")
except Exception as e:
    print(f"\n程序运行错误：{e}")
    sys.exit(1)
