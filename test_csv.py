import csv
with open('c:/Users/Administrator/Documents/trae_projects/L2 DLL/data/tq_signals/tq_signals.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    count = 0
    for row in reader:
        count += 1
        content = row.get('content', '')
        if content:
            content = content[:30].replace('\n', ' ')
        print(f"Row {count}: time={row.get('time')}, processed={row.get('is_processed')}, content={content}...")
    print(f"Total: {count} rows")