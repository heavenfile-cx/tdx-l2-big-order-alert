import json
import time

with open(r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\shared\snapshots.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"总股票数: {len(data)}")
print("\n时间戳分析:")

old_count = 0
new_count = 0
now = time.time()

for code, snapshot in data.items():
    ts = snapshot.get('timestamp', 0)
    diff = now - ts
    
    if diff > 3600:  # 超过1小时
        old_count += 1
        print(f"  旧数据: {code} - {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))} (diff: {int(diff)}秒)")
    else:
        new_count += 1

print(f"\n新数据: {new_count} 只")
print(f"旧数据: {old_count} 只")
print(f"当前时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now))}")
