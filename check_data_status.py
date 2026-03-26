import json
import time
from datetime import datetime

with open(r'c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\shared\snapshots.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"股票数量: {len(data)}")
print("-" * 60)

new_count = 0
old_count = 0
now_ts = time.time()

for code, info in list(data.items())[:20]:
    ts = info.get('timestamp', 0)
    ver = info.get('version', 0)
    age_hours = (now_ts - ts) / 3600 if ts else 999
    
    status = "新" if age_hours < 1 else "旧"
    if status == "新":
        new_count += 1
    else:
        old_count += 1
    
    dt = datetime.fromtimestamp(ts).strftime('%H:%M:%S') if ts else "N/A"
    print(f"{code}: ts={dt}, ver={ver}, age={age_hours:.1f}h [{status}]")

print("-" * 60)
print(f"新数据(1小时内): {new_count}")
print(f"旧数据(1小时以上): {old_count}")
