import os

block_dir = r"D:\new_tdx64\T0002\blocknew"
cc_file = os.path.join(block_dir, "CC.blk")

with open(cc_file, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()

print("CC.blk 持仓板块股票:")
for i, line in enumerate(lines):
    code = line.strip()
    if code:
        # 转换为标准股票代码格式
        if code.startswith('0'):
            std_code = code + ".SZ"
        elif code.startswith('6'):
            std_code = code + ".SH"
        elif code.startswith('3'):
            std_code = code + ".SZ"
        elif code.startswith('4'):
            std_code = code + ".BJ"
        else:
            std_code = code
        print(f"  {std_code}")

print(f"\n共 {len([l for l in lines if l.strip()])} 只股票")