with open(r'c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\ddyj_monitor_l2.log', 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()
    print(f'Total lines: {len(lines)}')
    print(''.join(lines[-30:]))
