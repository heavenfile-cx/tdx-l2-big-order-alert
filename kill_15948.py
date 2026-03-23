import psutil
import os

target_pid = 15948
try:
    p = psutil.Process(target_pid)
    print(f"Killing PID={target_pid}")
    p.kill()
    print("Killed")
except Exception as e:
    print(f"Error: {e}")
