import psutil
try:
    p = psutil.Process(10856)
    print(f"PID 10856 is_running: {p.is_running()}")
except:
    print("PID 10856 not found")
