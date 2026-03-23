import psutil

try:
    p = psutil.Process(10856)
    print(f"PID 10856 is_running: {p.is_running()}")
    print(f"PID 10856 name: {p.name()}")
    print(f"PID 10856 cmdline: {p.cmdline()}")
except psutil.NoSuchProcess:
    print("PID 10856 not found")
