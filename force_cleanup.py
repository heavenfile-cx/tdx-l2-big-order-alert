#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""强制清理所有 TQ 相关进程"""

import psutil
import time
import os

print("=" * 60)
print("强制清理 TQ 相关进程")
print("=" * 60)

# 要清理的进程关键词
keywords = ['tq_data_service', 'test_simple', 'test_tq', 'test_direct', 'test_consumer', 'launcher', 'auto_runner']
current_pid = os.getpid()

print(f"\n当前进程 PID: {current_pid}\n")

# 第一轮：查找所有目标进程
target_procs = []
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['pid'] == current_pid:
            continue
        
        cmdline = ' '.join(proc.info['cmdline'] or [])
        
        # 检查是否包含关键词
        if any(k in cmdline.lower() for k in keywords):
            target_procs.append({
                'pid': proc.info['pid'],
                'name': proc.info['name'],
                'cmdline': cmdline[:100]
            })
    except:
        pass

if not target_procs:
    print("✅ 没有发现需要清理的进程")
else:
    print(f"发现 {len(target_procs)} 个目标进程:")
    for p in target_procs:
        print(f"  PID={p['pid']}, 名称={p['name']}")
        print(f"     命令行：{p['cmdline']}")
    
    # 第二轮：强制终止
    print(f"\n开始强制终止进程...")
    killed = 0
    for p in target_procs:
        try:
            proc = psutil.Process(p['pid'])
            proc.kill()  # 强制终止
            print(f"✅ 已终止 PID={p['pid']}")
            killed += 1
            time.sleep(0.2)
        except Exception as e:
            print(f"❌ 无法终止 PID={p['pid']}: {e}")
    
    print(f"\n✅ 已终止 {killed}/{len(target_procs)} 个进程")

# 第三轮：检查通达信进程
print("\n" + "=" * 60)
print("检查通达信进程...")
tdx_procs = []
for proc in psutil.process_iter(['pid', 'name']):
    try:
        if 'tdxw' in proc.info['name'].lower() or 'tdx' in proc.info['name'].lower():
            tdx_procs.append({
                'pid': proc.info['pid'],
                'name': proc.info['name']
            })
    except:
        pass

if tdx_procs:
    print(f"发现 {len(tdx_procs)} 个通达信进程:")
    for p in tdx_procs:
        print(f"  PID={p['pid']}, 名称={p['name']}")
    print("\n💡 建议：如果 TQ 仍然无法初始化，请手动重启通达信客户端")
else:
    print("未发现通达信进程")

print("\n" + "=" * 60)
print("清理完成！")
print("=" * 60)

input("\n按回车退出...")
