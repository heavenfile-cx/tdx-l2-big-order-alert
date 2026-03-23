import psutil
import os
import time

print("=" * 60)
print("清理所有旧的 Python 监控进程")
print("=" * 60)

# 要清理的进程关键词
keywords_to_kill = ['tq_data_service', 'start_tq_service', 'ddyj_monitor', 'ddyj_consumer', 'test_direct_write', 'test_consumer_read', 'test_tq_']
current_pid = os.getpid()

killed = 0
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['pid'] == current_pid:
            continue
        
        cmdline = ' '.join(proc.info['cmdline'] or [])
        
        # 检查是否包含要清理的关键词
        if any(k in cmdline.lower() for k in keywords_to_kill):
            print(f"终止进程：PID={proc.info['pid']}")
            print(f"  命令行：{cmdline[:100]}")
            proc.terminate()
            killed += 1
            time.sleep(0.5)
    except Exception as e:
        print(f"无法终止进程 {proc.info['pid']}: {e}")

print(f"\n✅ 已终止 {killed} 个进程")
print("\n等待 5 秒让 TQ 释放...")
time.sleep(5)
print("完成！现在可以启动新的 TQ 服务了")
