from pytdx.reader import BlockReader
import os

path = r'D:\new_tdx64\T0002\hq_cache\infoharbor_block.dat'
result = []

result.append(f"File exists: {os.path.exists(path)}")

try:
    df = BlockReader().get_df(path)
    result.append(f"Rows: {len(df)}")
    result.append(f"Columns: {df.columns.tolist()}")

    if 'blockname' in df.columns:
        blocks = df['blockname'].unique()
        result.append(f"Unique blocks: {len(blocks)}")

        keywords = ['储能', '电力', '风电', '光伏', '虚拟电厂', '绿色电力', '半导体']
        for kw in keywords:
            matches = [b for b in blocks if kw in str(b)]
            if matches:
                for m in matches[:3]:
                    stocks = df[df['blockname'] == m]['code'].tolist()
                    result.append(f"  {m}: {len(stocks)} stocks")
except Exception as e:
    result.append(f"Error: {e}")
    import traceback
    result.append(traceback.format_exc())

result.append("Done.")

with open(r'c:\Users\Administrator\Documents\trae_projects\L2 DLL\block_test_result.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(result))