import psutil
import os

print("=" * 60)
print("查找占用 TQ 的 Python 进程")
print("=" * 60)

current_pid = os.getpid()
print(f"当前进程 PID: {current_pid}\n")

found = 0
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['pid'] == current_pid:
            continue
        
        if 'python' in proc.info['name'].lower():
            cmdline = ' '.join(proc.info['cmdline'] or [])
            print(f"发现 Python 进程:")
            print(f"  PID: {proc.info['pid']}")
            print(f"  名称：{proc.info['name']}")
            print(f"  命令行：{cmdline[:200]}")
            
            # 检查是否包含监控相关关键词
            if any(k in cmdline.lower() for k in ['ddyj', 'monitor', 'tq', 'tdx']):
                print(f"  ⚠️  可能是占用 TQ 的进程！")
            print()
            found += 1
    except:
        pass

if found == 0:
    print("未发现其他 Python 进程")
else:
    print(f"共发现 {found} 个其他 Python 进程")

print("\n建议：")
print("1. 如果有旧的监控程序在运行，请先停止")
print("2. 或者重启通达信客户端释放 TQ 连接")

input("\n按回车退出...")
