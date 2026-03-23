# 清理所有 Python 监控进程
import psutil
import os

print("=" * 60)
print("清理 Python 监控进程")
print("=" * 60)

current_pid = os.getpid()
killed_count = 0

for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        # 跳过自己
        if proc.info['pid'] == current_pid:
            continue
        
        if 'python' in proc.info['name'].lower():
            cmdline = ' '.join(proc.info['cmdline'] or [])
            # 查找监控相关的进程
            if any(keyword in cmdline.lower() for keyword in ['ddyj', 'monitor', 'tdx', '通达信']):
                print(f"\n发现目标进程：")
                print(f"  PID: {proc.info['pid']}")
                print(f"  命令：{cmdline[:100]}")
                
                try:
                    proc.kill()
                    print(f"  ✅ 已停止")
                    killed_count += 1
                except Exception as e:
                    print(f"  ❌ 停止失败：{e}")
    except:
        pass

print("\n" + "=" * 60)
print(f"清理完成，共停止 {killed_count} 个进程")
print("=" * 60)

input("\n按回车键退出...")
