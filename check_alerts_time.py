import json
import time

with open(r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\shared\alerts.json", 'r', encoding='utf-8') as f:
    alerts = json.load(f)

print(f"总预警数: {len(alerts)}")
print("\n预警时间分析:")

now = time.time()
for i, alert in enumerate(alerts[:10]):
    ts = alert.get('timestamp', 0)
    diff = now - ts
    time_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))
    print(f"  {i+1}. {alert.get('code', 'N/A')} - {time_str} (diff: {int(diff)}秒)")
    print(f"     价格: {alert.get('price', 0)}, 类型: {alert.get('alert_type', 'N/A')}")

print(f"\n当前时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now))}")
