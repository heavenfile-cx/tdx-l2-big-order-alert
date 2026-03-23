# 查找所有电力相关的系统板块
import os
import re

TDX_DIR = r"D:\new_tdx64\T0002"
SYSTEM_BLOCK_DIR = os.path.join(TDX_DIR, "hq_cache")
INFOHARBOR_BLOCK_FILE = os.path.join(SYSTEM_BLOCK_DIR, "infoharbor_block.dat")

def find_power_blocks():
    """查找所有电力相关的板块"""
    if not os.path.exists(INFOHARBOR_BLOCK_FILE):
        print(f"文件不存在：{INFOHARBOR_BLOCK_FILE}")
        return
    
    # 只搜索"电力"关键词
    power_keywords = ['电力']
    found_blocks = []
    
    with open(INFOHARBOR_BLOCK_FILE, 'r', encoding='gbk', errors='ignore') as f:
        content = f.read()
    
    lines = content.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 检查是否是板块标题行（包括各种前缀）
        if line.startswith('#GN_') or line.startswith('#HY_') or line.startswith('#DQ_'):
            parts = line.split(',')
            if len(parts) >= 1:
                # 提取板块名称（去掉前缀）
                full_name = parts[0]
                if full_name.startswith('#GN_'):
                    block_name = full_name.replace('#GN_', '')
                    block_type = "概念"
                elif full_name.startswith('#HY_'):
                    block_name = full_name.replace('#HY_', '')
                    block_type = "行业"
                elif full_name.startswith('#DQ_'):
                    block_name = full_name.replace('#DQ_', '')
                    block_type = "地域"
                else:
                    continue
                
                block_code = parts[2] if len(parts) >= 3 else "N/A"
                
                # 检查是否包含"电力"关键词
                for keyword in power_keywords:
                    if keyword in block_name:
                        found_blocks.append({
                            'name': block_name,
                            'code': block_code,
                            'type': block_type,
                            'full_line': line
                        })
                        break
    
    print("=" * 80)
    print("找到的电力相关板块:")
    print("=" * 80)
    
    for block in found_blocks:
        print(f"{block['name']:20} | {block['code']:15} | {block['type']:6}")
    
    print("=" * 80)
    print(f"共找到 {len(found_blocks)} 个电力相关板块")
    
    # 输出更新后的映射
    print("\n建议的板块映射配置:")
    print("BLOCK_FILE_MAP = {")
    for block in found_blocks:
        # 创建简单的键名
        if block['type'] == '行业':
            key = f"{block['name']} (行业)"
        elif block['type'] == '概念':
            key = f"{block['name']} (概念)"
        else:
            key = block['name']
        print(f"    '{key}': '{block['code']}',  # {block['type']}板块")
    print("}")

if __name__ == "__main__":
    find_power_blocks()
