#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大单预警 - CSV文件监控TQ策略
监控CSV文件，将信号推送到通达信TQ信号列表
"""

import os
import sys
import io
import time
import csv

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

CSV_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL\data\tq_signals\tq_signals.csv"
FIELD_NAMES = ["time", "strategy", "type", "content", "is_processed"]
POLL_INTERVAL = 3
PROGRAM_NAME = "DDYJ大单预警CSV监控"
PROGRAM_VERSION = "v1.4"

tdx_paths = [
    r'D:\new_tdx64\PYPlugins',
    r'D:\new_tdx64\PYPlugins\user',
    r'D:\new_tdx64\PYPlugins\sys',
]
for p in tdx_paths:
    if p not in sys.path:
        sys.path.insert(0, p)

def log(msg):
    print(f"[{PROGRAM_NAME}] {msg}", flush=True)

def initializeTQ():
    try:
        from tqcenter import tq
        log("正在初始化 TQ...")
        tq._initialized = False
        tq.run_id = -1
        tq.initialize(__file__)
        log("TQ 初始化成功")
        return tq
    except Exception as e:
        log(f"TQ 初始化失败: {e}")
        return None

def unescape_content(content: str) -> str:
    return content.replace("<NEWLINE>", "\n")

def test_tq_send_signal(tq_api):
    if tq_api is None:
        log("TQ API为空，跳过测试")
        return False

    try:
        test_content = "688318.SH|测试：大单预警信号"
        tq_api.send_bt_data(test_content)
        log("已发送TQ测试信号send_bt_data，请检查信号列表")
        return True
    except Exception as e:
        log(f"测试信号发送失败: {e}")
        return False

def read_and_push_signals(tq_api):
    if not os.path.exists(CSV_PATH):
        log(f"CSV文件不存在: {CSV_PATH}")
        return

    all_rows = []
    unprocessed_count = 0

    try:
        with open(CSV_PATH, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                all_rows.append(row)

        for row in all_rows:
            is_processed = row.get('is_processed', '').strip().lower()
            if is_processed == 'false':
                content = unescape_content(row.get('content', ''))

                if tq_api is not None:
                    try:
                        tq_api.send_message(content)
                        log(f"已推送信号: {content[:20]}...")
                    except Exception as e:
                        log(f"推送信号失败: {e}")

                row['is_processed'] = 'True'
                unprocessed_count += 1

        if unprocessed_count > 0:
            with open(CSV_PATH, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=FIELD_NAMES, quoting=csv.QUOTE_MINIMAL)
                writer.writeheader()
                writer.writerows(all_rows)
            log(f"处理完成: {unprocessed_count}条新信号")

    except Exception as e:
        log(f"处理CSV失败: {e}")

def main():
    log(f"{PROGRAM_NAME} v{PROGRAM_VERSION} 启动")
    log(f"监控文件: {CSV_PATH}")

    tq_api = initializeTQ()

    if tq_api is None:
        log("TQ初始化失败，退出")
        time.sleep(5)
        return

    if not test_tq_send_signal(tq_api):
        log("TQ接口异常，请检查通达信量化功能是否开启")
        time.sleep(5)
        return

    log("开始监控CSV文件...")

    while True:
        try:
            read_and_push_signals(tq_api)
            time.sleep(POLL_INTERVAL)
        except KeyboardInterrupt:
            log("监控已停止")
            break
        except Exception as e:
            log(f"主循环异常: {e}")
            time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()