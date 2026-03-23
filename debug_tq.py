import sys
import io
import os

log_file = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\tq_debug.log"

try:
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write("开始调试...\n")

        tdx_paths = [
            r'D:\new_tdx64\PYPlugins',
            r'D:\new_tdx64\PYPlugins\user',
            r'D:\new_tdx64\PYPlugins\sys',
        ]
        for p in tdx_paths:
            if p not in sys.path:
                sys.path.insert(0, p)

        try:
            import tqcenter
            f.write(f"tqcenter type: {type(tqcenter)}\n")
            f.write(f"tqcenter.tq type: {type(tqcenter.tq)}\n")
            f.write(f"tqcenter.tq dir: {[x for x in dir(tqcenter.tq) if not x.startswith('_')]}\n\n")

            tq = tqcenter.tq
            methods = [x for x in dir(tq) if 'send' in x.lower() or 'signal' in x.lower()]
            f.write(f"tq methods with 'send' or 'signal': {methods}\n\n")

            all_methods = [x for x in dir(tq) if not x.startswith('_')]
            f.write(f"tq all methods: {all_methods}\n")

        except Exception as e:
            f.write(f"Error: {e}\n")
            import traceback
            traceback.print_exc(file=f)

    print(f"调试结果已写入: {log_file}")

except Exception as e:
    print(f"Failed: {e}")