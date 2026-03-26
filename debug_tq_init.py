import time
import sys
import os
import json

sys.path.insert(0, r'D:\new_tdx64\PYPlugins\user')
sys.path.insert(0, r'D:\new_tdx64\PYPlugins\sys')

print("=" * 50)
print("调试tqcenter初始化")
print("=" * 50)

from tqcenter import tq

print(f"1. 检查通达信进程...")
import subprocess
result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq TdxW.exe'], capture_output=True, text=True)
print(result.stdout)

print(f"\n2. 检查DLL...")
try:
    from tqcenter import dll
    print(f"   dll模块: {dll}")
    print(f"   dll路径: {getattr(dll, '__file__', 'N/A')}")
except Exception as e:
    print(f"   加载dll失败: {e}")

print(f"\n3. 尝试直接调用InitConnect...")
try:
    init_path = r"D:\new_tdx64\PYPlugins\user\start_tdx_server.py"
    file_name = init_path.encode('utf-8')
    dll_path_str = b''
    run_mode = 0
    
    from tqcenter.dll import InitConnect, get_python_version_number
    ptr = InitConnect(file_name, dll_path_str, run_mode, get_python_version_number())
    
    if len(ptr) > 0:
        ptr_str = ptr.decode('utf-8')
        print(f"   返回: {ptr_str}")
        ptr_json = json.loads(ptr_str)
        print(f"   ErrorId: {ptr_json.get('ErrorId')}")
        print(f"   Error: {ptr_json.get('Error')}")
        print(f"   run_id: {ptr_json.get('run_id')}")
    else:
        print("   返回为空")
        
except Exception as e:
    print(f"   调用失败: {e}")
    import traceback
    traceback.print_exc()
