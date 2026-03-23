# -*- coding: utf-8 -*-
# 通达信 L2 数据读取器
# 监控 D:\tdx_l2_data\ 目录，读取导出的 L2 数据
import os
import time
import csv
from datetime import datetime

DATA_PATH = r"D:\tdx_l2_data"

class L2QuoteData:
    """L2十档行情数据"""
    def __init__(self, code):
        self.code = code
        self.name = ""
        self.update_time = None
        self.ask_price = [0] * 10   # 卖价 1-10
        self.ask_volume = [0] * 10  # 卖量 1-10
        self.bid_price = [0] * 10   # 买价 1-10
        self.bid_volume = [0] * 10  # 买量 1-10

def read_l2_quote_csv(code):
    """读取L2十档行情CSV文件"""
    file_path = os.path.join(DATA_PATH, f"l2_quote_{code}.csv")
    
    if not os.path.exists(file_path):
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        if len(lines) < 2:
            return None
        
        data = L2QuoteData(code)
        
        # 读取表头和数据
        headers = lines[0].strip().split(',')
        values = lines[-1].strip().split(',')
        
        # 建立表头索引
        header_map = {h: i for i, h in enumerate(headers)}
        
        # 解析数据
        for h, i in header_map.items():
            if i >= len(values):
                continue
            v = values[i].strip()
            
            # 解析卖价卖量
            if '卖' in h and '价' in h:
                idx = int(h.replace('卖','').replace('价','')) - 1
                if 0 <= idx < 10:
                    try:
                        data.ask_price[idx] = float(v)
                    except:
                        pass
            elif '卖' in h and '量' in h:
                idx = int(h.replace('卖','').replace('量','')) - 1
                if 0 <= idx < 10:
                    try:
                        data.ask_volume[idx] = int(v)
                    except:
                        pass
            # 解析买价买量
            elif '买' in h and '价' in h:
                idx = int(h.replace('买','').replace('价','')) - 1
                if 0 <= idx < 10:
                    try:
                        data.bid_price[idx] = float(v)
                    except:
                        pass
            elif '买' in h and '量' in h:
                idx = int(h.replace('买','').replace('量','')) - 1
                if 0 <= idx < 10:
                    try:
                        data.bid_volume[idx] = int(v)
                    except:
                        pass
        
        return data
        
    except Exception as e:
        print(f"读取文件失败 {file_path}: {e}")
        return None

def display_l2_quote(data):
    """显示L2十档行情"""
    if not data:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 无数据")
        return
    
    print(f"\n[{'='*60}]")
    print(f"股票代码: {data.code}  更新时间: {datetime.now().strftime('%H:%M:%S')}")
    print(f"[{'='*60}]")
    print(f"{'卖出价':>12} {'卖出量':>12} | {'买入价':>12} {'买入量':>12}")
    print(f"{'-'*60}")
    
    for i in range(10):
        ask_p = data.ask_price[i]
        ask_v = data.ask_volume[i]
        bid_p = data.bid_price[i]
        bid_v = data.bid_volume[i]
        
        if ask_p > 0 or bid_p > 0:
            print(f"{ask_p:>12.2f} {ask_v:>12,d} | {bid_p:>12.2f} {bid_v:>12,d}")
    
    # 显示买卖盘口
    if data.bid_price[0] > 0 and data.ask_price[0] > 0:
        spread = data.ask_price[0] - data.bid_price[0]
        mid = (data.ask_price[0] + data.bid_price[0]) / 2
        print(f"\n买一: {data.bid_price[0]:.2f}  卖一: {data.ask_price[0]:.2f}  中间价: {mid:.2f}  价差: {spread:.2f}")

def monitor_l2_data(code="000001", interval=1):
    """监控L2数据变化"""
    print(f"开始监控 L2 数据: {code}")
    print(f"数据目录: {DATA_PATH}")
    print(f"刷新间隔: {interval}秒")
    print("按 Ctrl+C 停止")
    print("-" * 60)
    
    last_mtime = 0
    
    try:
        while True:
            file_path = os.path.join(DATA_PATH, f"l2_quote_{code}.csv")
            
            if os.path.exists(file_path):
                mtime = os.path.getmtime(file_path)
                
                # 文件有更新
                if mtime != last_mtime:
                    last_mtime = mtime
                    data = read_l2_quote_csv(code)
                    display_l2_quote(data)
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 等待数据文件生成...")
            
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\n\n监控已停止")

if __name__ == "__main__":
    monitor_l2_data("000001", 1)
