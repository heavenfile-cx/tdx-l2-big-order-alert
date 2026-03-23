import psutil
try:
    p = psutil.Process(9304)
    print(f"PID 9304 is_running: {p.is_running()}")
    print(f"cmdline: {p.cmdline()}")
except:
    print("PID 9304 not found")
