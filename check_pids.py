import psutil

pids = [9304, 14028, 21224]
for pid in pids:
    try:
        p = psutil.Process(pid)
        print(f"PID {pid}: RUNNING, cmdline={p.cmdline()}")
    except:
        print(f"PID {pid}: NOT FOUND")
