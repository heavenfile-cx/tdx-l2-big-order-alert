import os
import sys
import tempfile

LOCK_FILE = os.path.join(tempfile.gettempdir(), "tdx_server.lock")

def check_single_instance():
    try:
        if os.path.exists(LOCK_FILE):
            with open(LOCK_FILE, 'r') as f:
                pid = f.read().strip()
            if pid:
                try:
                    import psutil
                    if psutil.pid_exists(int(pid)):
                        return False
                except:
                    pass
        
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
        return True
    except Exception as e:
        print(f"单实例检测失败: {e}")
        return True

def release_lock():
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except:
        pass
