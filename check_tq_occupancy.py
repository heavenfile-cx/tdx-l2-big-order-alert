# 检查 TQ 占用情况
import sys
import os
import psutil

print("=" * 60)
print("检查 TQ 占用情况")
print("=" * 60)

# 1. 检查 Python 进程
print("\n1. 检查 Python 进程:")
python_processes = []
for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cwd']):
    try:
        if 'python' in proc.info['name'].lower():
            cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
            cwd = proc.info['cwd']
            python_processes.append({
                'pid': proc.info['pid'],
                'cmdline': cmdline,
                'cwd': cwd
            })
            print(f"\n  PID: {proc.info['pid']}")
            print(f"  命令行：{cmdline[:200]}")
            print(f"  工作目录：{cwd}")
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

if not python_processes:
    print("  没有找到 Python 进程")

# 2. 检查通达信进程
print("\n2. 检查通达信进程:")
tdx_processes = []
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if 'tdx' in proc.info['name'].lower() or '通达信' in proc.info['name']:
            cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
            tdx_processes.append({
                'pid': proc.info['pid'],
                'name': proc.info['name'],
                'cmdline': cmdline
            })
            print(f"\n  PID: {proc.info['pid']}")
            print(f"  名称：{proc.info['name']}")
            print(f"  命令行：{cmdline[:200]}")
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

if not tdx_processes:
    print("  没有找到通达信进程")

# 3. 尝试导入 TQ 并检查状态
print("\n3. 检查 TQ 模块状态:")
tdx_paths = [r'D:\new_tdx64\PYPlugins', r'D:\new_tdx64\PYPlugins\user', r'D:\new_tdx64\PYPlugins\sys']
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from tqcenter import tq
    print(f"  ✓ TQ 模块导入成功")
    print(f"  _initialized: {getattr(tq, '_initialized', 'N/A')}")
    print(f"  tq 对象：{tq}")
    print(f"  tq 类型：{type(tq)}")
    
    # 检查模块文件
    import inspect
    tq_file = inspect.getfile(tq)
    print(f"  TQ 模块文件：{tq_file}")
    
except Exception as e:
    print(f"  ✗ TQ 模块导入失败：{e}")

# 4. 检查 TQ 模块的初始化逻辑
print("\n4. 检查 TQ 模块源码:")
try:
    from tqcenter import tq
    import inspect
    
    # 获取 _auto_initialize 方法
    if hasattr(tq, '_auto_initialize'):
        source = inspect.getsource(tq._auto_initialize)
        # 查找关键信息
        if '已有同名策略运行' in source:
            print("  ✓ 找到'已有同名策略运行'检查逻辑")
            # 打印相关代码段
            lines = source.split('\n')
            for i, line in enumerate(lines):
                if '已有同名策略运行' in line or '同名策略' in line:
                    # 打印前后 5 行
                    start = max(0, i-5)
                    end = min(len(lines), i+5)
                    print(f"\n  相关代码 (行{i+1}):")
                    for j in range(start, end):
                        print(f"    {lines[j]}")
    
    # 检查 initialize 方法
    if hasattr(tq, 'initialize'):
        source = inspect.getsource(tq.initialize)
        if 'strategy_id' in source.lower() or 'strategy' in source.lower():
            print("\n  ✓ initialize 方法使用 strategy_id")
            
except Exception as e:
    print(f"  无法检查源码：{e}")

print("\n" + "=" * 60)
print("检查完成")
print("=" * 60)
