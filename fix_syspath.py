with open(r'D:\new_tdx64\PYPlugins\user\ddyj_single_file.py', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace(
    'sys.path.insert(0, r"c:\\Users\\Administrator\\Documents\\trae_projects\\L2 DLL")',
    'sys.path.insert(0, r"D:\\new_tdx64\\PYPlugins\\user")'
)

with open(r'D:\new_tdx64\PYPlugins\user\ddyj_single_file.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("修改完成")