with open(r'D:\new_tdx64\PYPlugins\user\ddyj_single_file.py', 'r', encoding='utf-8') as f:
    content = f.read()

old_alias = '''        self.alias_to_block = {
            "持仓": "CC",
            "策略自选": "策略自选",
        }'''

new_alias = '''        self.alias_to_block = {
            "持仓": "CC",
            "策略自选": "策略自选",
            "绿色电力": "GN_绿色电力",
            "储能": "GN_储能",
            "风电": "GN_风电",
            "光伏": "GN_光伏",
            "虚拟电厂": "GN_虚拟电厂",
            "半导体": "ZS_半导体50",
            "前高异动": "QGYD",
            "放量回调": "FLHD",
        }'''

content = content.replace(old_alias, new_alias)

with open(r'D:\new_tdx64\PYPlugins\user\ddyj_single_file.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("修改完成")