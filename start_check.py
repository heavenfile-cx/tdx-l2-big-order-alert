# DDYJ Monitor L2 - 启动前检查脚本
# 功能：检查所有依赖和配置，确保程序能正常启动

import sys
import os
from pathlib import Path

print("=" * 60)
print("DDYJ Monitor L2 - 启动前检查")
print("=" * 60)

# 颜色定义
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def check_result(name, condition, error_msg=""):
    """检查结果并打印"""
    if condition:
        print(f"{Colors.GREEN}✓{Colors.END} {name}")
        return True
    else:
        print(f"{Colors.RED}✗{Colors.END} {name}")
        if error_msg:
            print(f"  {Colors.YELLOW}提示：{error_msg}{Colors.END}")
        return False

# 检查项统计
checks_passed = 0
checks_total = 0

# 1. 检查 Python 版本
print(f"\n{Colors.BLUE}[1/8] 检查 Python 版本{Colors.END}")
checks_total += 1
if sys.version_info >= (3, 6):
    check_result(f"Python 版本：{sys.version}", True)
    checks_passed += 1
else:
    check_result("Python 版本 >= 3.6", False, "请升级 Python 到 3.6 或更高版本")

# 2. 检查必需的文件
print(f"\n{Colors.BLUE}[2/8] 检查必需文件{Colors.END}")
required_files = [
    (r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\ddyj_monitor_l2_full.py", "主程序文件"),
    (r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\tdx_data_helper.py", "数据助手模块"),
    (r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt", "配置文件"),
]

for file_path, desc in required_files:
    checks_total += 1
    if os.path.exists(file_path):
        check_result(f"{desc}: {file_path}", True)
        checks_passed += 1
    else:
        check_result(f"{desc}: {file_path}", False, "文件不存在")

# 3. 检查 TDX 目录
print(f"\n{Colors.BLUE}[3/8] 检查通达信目录{Colors.END}")
tdx_dirs = [
    (r"D:\new_tdx64\T0002\blocknew", "板块文件夹"),
    (r"D:\new_tdx64\PYPlugins", "Python 插件目录"),
    (r"D:\new_tdx64\PYPlugins\sys", "系统插件目录"),
]

for dir_path, desc in tdx_dirs:
    checks_total += 1
    if os.path.exists(dir_path):
        check_result(f"{desc}: {dir_path}", True)
        checks_passed += 1
    else:
        check_result(f"{desc}: {dir_path}", False, "目录不存在")

# 4. 检查本地板块文件
print(f"\n{Colors.BLUE}[4/8] 检查本地板块文件{Colors.END}")
block_files = [
    (r"D:\new_tdx64\T0002\blocknew\ZXG.blk", "自选股"),
    (r"D:\new_tdx64\T0002\blocknew\CC.blk", "持仓"),
    (r"D:\new_tdx64\T0002\blocknew\DXBXC.blk", "短线备选池"),
    (r"D:\new_tdx64\T0002\blocknew\QGYD.blk", "前高异动"),
    (r"D:\new_tdx64\T0002\blocknew\FLHD.blk", "放量回调"),
]

for file_path, desc in block_files:
    checks_total += 1
    if os.path.exists(file_path):
        check_result(f"{desc}", True)
        checks_passed += 1
    else:
        check_result(f"{desc}", False, "文件不存在，但不影响运行")

# 5. 检查 Python 依赖
print(f"\n{Colors.BLUE}[5/8] 检查 Python 依赖{Colors.END}")
required_modules = [
    ("requests", "HTTP 请求库"),
    ("psutil", "系统监控库"),
]

for module_name, desc in required_modules:
    checks_total += 1
    try:
        __import__(module_name)
        check_result(f"{desc} ({module_name})", True)
        checks_passed += 1
    except ImportError:
        check_result(f"{desc} ({module_name})", False, f"请运行：pip install {module_name}")

# 6. 检查 TQ 模块
print(f"\n{Colors.BLUE}[6/8] 检查 TQ 模块{Colors.END}")
checks_total += 1
try:
    sys.path.insert(0, r"D:\new_tdx64\PYPlugins\sys")
    from tqcenter import tq
    check_result("TQ 模块导入成功", True)
    checks_passed += 1
except Exception as e:
    check_result("TQ 模块导入", False, f"错误：{e}")

# 7. 检查配置文件内容
print(f"\n{Colors.BLUE}[7/8] 检查配置文件{Colors.END}")
config_file = r"D:\new_tdx64\PYPlugins\user\ddyj_config.txt"
checks_total += 1
if os.path.exists(config_file):
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read()
            has_zxg = 'zxg' in content or '策略自选' in content
            has_cc = 'CC' in content or '持仓' in content
            
            if has_zxg or has_cc:
                check_result("配置文件格式正确", True)
                checks_passed += 1
            else:
                check_result("配置文件内容", False, "至少需要包含 'zxg' 或 'CC'")
    except Exception as e:
        check_result("配置文件读取", False, f"错误：{e}")
else:
    check_result("配置文件", False, "文件不存在")

# 8. 检查 TQ 连接状态
print(f"\n{Colors.BLUE}[8/8] 检查 TQ 连接状态{Colors.END}")
checks_total += 1
try:
    # 注意：这里只检查模块是否可用，不实际初始化
    from tqcenter import tq
    is_initialized = getattr(tq, '_initialized', False)
    
    if is_initialized:
        check_result("TQ 已初始化", False, "TQ 已被其他程序占用，需要重启通达信")
    else:
        check_result("TQ 未初始化（可以启动）", True)
        checks_passed += 1
except Exception as e:
    check_result("TQ 状态检查", False, f"错误：{e}")

# 总结
print("\n" + "=" * 60)
print(f"检查结果：{checks_passed}/{checks_total} 通过")
print("=" * 60)

if checks_passed == checks_total:
    print(f"\n{Colors.GREEN}✓ 所有检查通过！可以启动程序{Colors.END}")
    print(f"\n{Colors.BLUE}启动命令:{Colors.END}")
    print(f"  python ddyj_monitor_l2_full.py")
    print(f"\n{Colors.YELLOW}重要提示:{Colors.END}")
    print(f"  1. 确保通达信客户端已启动")
    print(f"  2. 确保没有其他程序占用 TQ 连接")
    print(f"  3. 如果 TQ 初始化失败，请重启通达信客户端")
    sys.exit(0)
else:
    print(f"\n{Colors.RED}✗ 有 {checks_total - checks_passed} 项检查未通过{Colors.END}")
    print(f"\n{Colors.YELLOW}建议:{Colors.END}")
    print(f"  1. 修复上述错误后再启动程序")
    print(f"  2. 如果是红色警告（非致命），可以忽略")
    sys.exit(1)
